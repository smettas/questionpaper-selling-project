"""Read-only faculty question browsing; selection is client-side in phase 7."""
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from django.urls import reverse
from question_bank.models import Chapter, Subtopic, Question
from .models import Assignment, FacultyAccess, SectionDraft


def assignment_for(request, pk):
    user = request.user
    if not user.is_active:
        raise PermissionDenied
    a = get_object_or_404(Assignment.objects.select_related('paper', 'faculty'), pk=pk)
    if not user.is_superuser:
        if a.faculty_id != user.pk or a.subject not in ('physics','chemistry','biology','mathematics') or not FacultyAccess.objects.filter(user=user, enabled=True, **{a.subject: True}).exists():
            raise PermissionDenied
    return a


@login_required
@never_cache
@require_GET
def workspace(request, pk):
    a = assignment_for(request, pk)
    chapters = list(Chapter.objects.filter(subject=a.subject).values('id','name','level').annotate(total=Count('subtopic__question',filter=Q(subtopic__question__active=True))).order_by('level','name'))
    topics = list(Subtopic.objects.filter(chapter__subject=a.subject).values('id','chapter_id','name').annotate(total=Count('question',filter=Q(question__active=True))).order_by('name'))
    d=SectionDraft.objects.filter(assignment=a).first()
    return render(request, 'internal_papers/workspace.html', {'a':a,'draft':d,'catalog':{'chapters':chapters,'topics':topics,'pattern':a.pattern,'start':a.start_number,'count':a.count,'selections':[{k:v for k,v in e.items() if k not in ('structured','artwork','hint')} for e in d.selections] if d else [],'revision':d.revision if d else 0,'status':d.status if d else 'draft'}})


def ids(params, name):
    values=params.getlist(name)
    if len(values)>1000 or any(not v.isascii() or not v.isdecimal() or len(v)>18 for v in values):
        raise ValueError('Invalid selection filter.')
    return [int(v) for v in values]


@login_required
@never_cache
@require_GET
def questions(request, pk):
    a=assignment_for(request,pk)
    try:
        chapters=ids(request.GET,'chapter'); topics=ids(request.GET,'topic')
        cursor=ids(request.GET,'after')
        if len(cursor)>1: raise ValueError('Invalid cursor.')
        difficulty=request.GET.get('difficulty',''); kind=request.GET.get('kind','')
        if difficulty not in ('','easy','moderate','hard') or kind not in ('','mcq','assertion-reason','statement','matching','graph','diagram'):
            raise ValueError('Invalid filter.')
    except ValueError as e:
        return JsonResponse({'error':str(e)},status=400)
    if not chapters or not topics: return JsonResponse({'questions':[],'next':None})
    qs=Question.objects.filter(active=True,subtopic__chapter__subject=a.subject,subtopic__chapter_id__in=chapters,subtopic_id__in=topics)
    if cursor: qs=qs.filter(pk__gt=cursor[0])
    if difficulty: qs=qs.filter(difficulty=difficulty)
    if kind in ('graph','diagram'): qs=qs.filter(question_visual=kind)
    elif kind:
        qs=qs.filter(question_kind=kind)
        if kind=='mcq': qs=qs.filter(question_visual='')
    search=request.GET.get('q','').strip()[:150]
    if search: qs=qs.filter(Q(structured__stem__icontains=search)|Q(subtopic__name__icontains=search))
    from paper_builder.views import inline_preview
    rows=list(qs.select_related('subtopic__chapter').order_by('pk')[:13]); output=[]
    for row in rows[:12]:
        preview=None; issue=''
        if row.structured:
            try: preview=inline_preview(row.structured)
            except (ValueError,TypeError,KeyError,RuntimeError): issue='Structured preview failed; choose another question.'
        elif not row.artwork: issue='Question image missing; choose another question.'
        output.append({'id':row.pk,'chapter':row.subtopic.chapter.name,'topic':row.subtopic.name,'difficulty':row.difficulty,'kind':row.question_kind,'visual':row.question_visual,'answer':row.correct_option,'preview':preview,'issue':issue,'image':reverse('question-asset',args=[row.pk,'question']) if row.artwork and not row.structured else None,'hint':reverse('question-asset',args=[row.pk,'hint']) if row.hint and not row.structured else None})
    return JsonResponse({'questions':output,'next':rows[11].pk if len(rows)>12 else None})


@login_required
@never_cache
def auto_action(request,pk,action):
    """Session/CSRF-protected browser adapter for the same native draft service."""
    import json
    from .native_studio import review_page
    from .auto_prepare import prepare
    a=assignment_for(request,pk)
    if action=='review' and request.method=='GET':
        offset=request.GET.get('offset','0')
        if not offset.isascii() or not offset.isdecimal() or len(offset)>4:
            return JsonResponse({'error':'Invalid offset.'},status=400)
        return JsonResponse(review_page(a,SectionDraft.objects.filter(assignment=a).first(),int(offset)))
    if action not in ('auto_fill','replace') or request.method!='POST':
        return JsonResponse({'error':'Invalid action or request method.'},status=405)
    try:
        if len(request.body)>500000: raise ValueError('Request too large.')
        data=json.loads(request.body)
        if not isinstance(data,dict): raise ValueError('Invalid request.')
        return JsonResponse(prepare(request,a,data,replace=action=='replace'))
    except (ValueError,TypeError,UnicodeDecodeError) as exc:
        return JsonResponse({'error':str(exc)},status=400)

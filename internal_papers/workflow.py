import json
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_GET
from question_bank.models import Question
from .models import Assignment, PaperRequest, SectionDraft, SectionEvent
from .workspace import assignment_for


def matches(pattern, q):
    if pattern == 'graph': return q.question_visual == 'graph'
    if pattern == 'graph_or_diagram': return q.question_visual in ('graph','diagram')
    kinds={'assertion_reason':('assertion-reason',),'multiple_statements':('statement',),'matching':('matching',),'statements_or_matching':('statement','matching')}
    if pattern in kinds: return q.question_kind in kinds[pattern]
    if pattern == 'numerical': return q.question_kind == 'numerical' and not q.question_visual
    # Numericals are plain-text MCQs, so saved standard slots stay valid.
    return q.question_kind in ('mcq','numerical') and not q.question_visual


def validate_selections(a, entries, submit=False, allow_unchecked=False):
    if not isinstance(entries,list) or len(entries)>a.count or len(a.pattern)!=a.count: raise ValueError('Invalid selection count or pattern.')
    if submit and len(entries)!=a.count: raise ValueError('Complete all question slots before submission.')
    slots=set(); seen=set(); result=[]
    for e in entries:
        if not isinstance(e,dict) or type(e.get('slot')) is not int or type(e.get('id')) is not int: raise ValueError('Invalid question selection.')
        i=e['slot']; pk=e['id']
        if not 0<=i<a.count or i in slots or pk in seen: raise ValueError('Duplicate or invalid slot/question.')
        slots.add(i); seen.add(pk)
        q=Question.objects.select_related('subtopic__chapter').filter(pk=pk,active=True,subtopic__chapter__subject=a.subject).first()
        if q is None: raise ValueError('Question unavailable or wrong subject: '+str(pk))
        pattern=a.pattern[i]; fallback=not matches(pattern,q)
        # A confirmed substitute is a plain-text MCQ; since the Numericals section
        # was split out, value-answer MCQs carry the 'numerical' label.
        if fallback and (q.question_kind not in ('mcq','numerical') or q.question_visual or e.get('fallback') is not True): raise ValueError('Unconfirmed question-type substitution.')
        if not allow_unchecked and pattern=='application' and e.get('application_checked') is not True: raise ValueError('Confirm application-oriented question.')
        if q.correct_option not in (1,2,3,4): raise ValueError('Invalid answer.')
        if q.structured:
            from paper_builder.views import inline_preview
            try: preview=inline_preview(q.structured)
            except (ValueError,TypeError,KeyError,RuntimeError) as exc: raise ValueError('Question preview failed: '+str(pk)) from exc
            if not preview or len(preview.get('options',[]))!=4: raise ValueError('Incomplete question options.')
            visual=any(x.get('placement')=='question' and x.get('png') for x in preview.get('diagrams',[]))
            if q.question_visual and not visual: raise ValueError('Required diagram missing.')
        else:
            if not q.artwork: raise ValueError('Question image missing.')
            visual=True
        if not allow_unchecked and visual and e.get('visual_checked') is not True: raise ValueError('Confirm visual accuracy before saving.')
        result.append({'slot':i,'id':pk,'topic':q.subtopic.name,'chapter':q.subtopic.chapter.name,'difficulty':q.difficulty,'kind':q.question_kind,'visual':q.question_visual,'answer':q.correct_option,'structured':q.structured,'artwork':str(q.artwork or ''),'hint':str(q.hint or ''),'fallback':fallback,'visual_checked':e.get('visual_checked') is True,'application_checked':e.get('application_checked') is True})
    return sorted(result,key=lambda x:x['slot'])


def event(a,d,user,action):
    SectionEvent.objects.create(assignment=a,actor=user,action=action,revision=d.revision,selections=d.selections,comment=d.comment)

@login_required
@never_cache
@require_POST
def save(request,pk):
    a=assignment_for(request,pk)
    try:
        data=json.loads(request.body)
        if not isinstance(data,dict) or data.get('action') not in ('save','submit') or type(data.get('revision')) is not int: raise ValueError('Invalid request.')
        with transaction.atomic():
            PaperRequest.objects.select_for_update().get(pk=a.paper_id)
            a=assignment_for(request,pk)
            d=SectionDraft.objects.filter(assignment=a).first()
            if d and d.status not in ('draft','returned'): raise ValueError('Section is locked. Admin must return it for correction.')
            if data['revision']!=(d.revision if d else 0): return JsonResponse({'error':'Draft changed elsewhere. Reload before saving.'},status=409)
            submit=data['action']=='submit'
            entries=validate_selections(a,data.get('selections'),submit)
            if submit and data.get('require_reviewed_snapshot') is True:
                # Review must refer to the exact saved content, not a silently edited bank row.
                comparable=lambda rows:[{k:v for k,v in e.items() if k not in ('visual_checked','application_checked')} for e in rows]
                if d is None or comparable(entries)!=comparable(d.selections):
                    raise ValueError('Saved question content changed. Refresh and replace the affected questions before submitting.')
            if submit:
                other=SectionDraft.objects.filter(assignment__paper_id=a.paper_id,status__in=('submitted','approved')).exclude(assignment=a)
                used={e['id'] for o in other for e in o.selections}
                if used.intersection(e['id'] for e in entries): raise ValueError('Question already submitted in another subject section.')
            if d is None: d=SectionDraft(assignment=a)
            d.selections=entries;d.updated_by=request.user;d.revision+=1;d.status='submitted' if submit else 'draft';d.save()
            event(a,d,request.user,data['action'])
        return JsonResponse({'revision':d.revision,'status':d.status,'count':len(entries)})
    except (ValueError,TypeError,UnicodeDecodeError) as exc: return JsonResponse({'error':str(exc)},status=400)

@login_required
@never_cache
@require_GET
def review(request,pk):
    if not request.user.is_active or not request.user.is_superuser: raise PermissionDenied
    a=assignment_for(request,pk)
    d=SectionDraft.objects.filter(assignment=a).first()
    return render(request,'internal_papers/review.html',{'a':a,'d':d})

@login_required
@never_cache
@require_POST
def decision(request,pk):
    if not request.user.is_active or not request.user.is_superuser: raise PermissionDenied
    a=assignment_for(request,pk)
    action=request.POST.get('action');comment=request.POST.get('comment','').strip()[:4000]
    with transaction.atomic():
        PaperRequest.objects.select_for_update().get(pk=a.paper_id)
        d=SectionDraft.objects.filter(assignment=a).first()
        if not d or str(d.revision)!=request.POST.get('revision'): return JsonResponse({'error':'Reload review; revision changed.'},status=409)
        if action=='approve' and d.status=='submitted':
            try:
                if validate_selections(a,d.selections,True)!=d.selections: raise ValueError("Question bank changed; return for correction and resubmit.")
            except ValueError as exc: return JsonResponse({'error':str(exc)},status=400)
            d.status='approved'
        elif action=='return' and d.status in ('submitted','approved') and comment: d.status='returned'
        else: return JsonResponse({'error':'Invalid decision or missing correction comment.'},status=400)
        d.comment=comment;d.revision+=1;d.updated_by=request.user;d.save();event(a,d,request.user,action)
    from django.shortcuts import redirect
    return redirect('internal_papers:review',pk=pk)

"""Bearer-only native Internal Studio API; reuse the existing workflow validation."""
import base64
import json
from types import SimpleNamespace
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import JsonResponse, QueryDict, Http404
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from native_api.views import auth_user, serialize
from question_bank.models import Chapter, Subtopic, Question
from .models import Assignment, FacultyAccess, PaperRequest, SectionDraft, SectionEvent, GeneratedPaper
from .patterns import TEMPLATES, sections
from .forms import RequestForm, SectionForm
from .views import allowed
from .workspace import assignment_for, ids
from . import workflow, final_papers, reassignment


def error(message, status=400):
    return JsonResponse({'error':message}, status=status)


def admin(request):
    if not request.user.is_superuser: raise PermissionDenied


def visible(user):
    qs=Assignment.objects.select_related('paper','faculty','draft')
    if user.is_superuser: return qs
    scope=Q(pk__in=[])
    for subject in ('physics','chemistry','biology','mathematics'):
        scope |= Q(subject=subject,**{'faculty__internal_paper_access__'+subject:True})
    return qs.filter(faculty=user,faculty__internal_paper_access__enabled=True).filter(scope)


def assignment_data(a):
    d=getattr(a,'draft',None)
    return {'id':a.pk,'paper':a.paper_id,'title':str(a.paper),'date':str(a.paper.exam_date),'deadline':a.paper.deadline.isoformat() if a.paper.deadline else None,'batch':a.paper.batch,'duration':a.paper.duration,'section':a.section,'subject':a.subject,'faculty':a.faculty.get_username(),'faculty_id':a.faculty_id,'chapters':a.chapters,'topics':a.topics,'instructions':a.paper.instructions,'start':a.start_number,'count':a.count,'pattern':a.pattern,'status':d.status if d else 'draft','selected':len(d.selections) if d else 0,'revision':d.revision if d else 0,'comment':d.comment if d else ''}


def catalog(a):
    return {'chapters':list(Chapter.objects.filter(subject=a.subject).values('id','name','level').annotate(total=Count('subtopic__question',filter=Q(subtopic__question__active=True))).order_by('level','name')),'topics':list(Subtopic.objects.filter(chapter__subject=a.subject).values('id','chapter_id','name').annotate(total=Count('question',filter=Q(question__active=True))).order_by('name'))}


def preview(q):
    try:
        r=serialize(q)
        if (r['image_only'] or r['visual']) and not any(d['placement']=='question' for d in r['diagrams']): raise ValueError('Missing figure')
        if not r['image_only'] and (not r['stem_blocks'] or len(r['options'])!=4): raise ValueError('Incomplete question')
        return r
    except (ValueError,TypeError,KeyError,RuntimeError,OSError):
        return {'id':q.pk,'issue':'Question preview unavailable. Select another question.'}


def snapshot(a,e):
    c=SimpleNamespace(name=e['chapter'],level=0,get_subject_display=lambda:a.subject)
    t=SimpleNamespace(chapter=c,chapter_id=0,name=e['topic'])
    q=Question(pk=e['id'],structured=e.get('structured') or {},artwork=e.get('artwork',''),hint=e.get('hint',''),correct_option=e['answer'],difficulty=e['difficulty'],question_kind=e['kind'],question_visual=e['visual'])
    # Native serializer needs a chapter object; the snapshot intentionally does not query mutable bank rows.
    proxy=SimpleNamespace(pk=q.pk,structured=q.structured,artwork=q.artwork,hint=q.hint,correct_option=q.correct_option,difficulty=q.difficulty,question_kind=q.question_kind,question_visual=q.question_visual,subtopic=t,subtopic_id=0)
    return preview(proxy)


def recent_used():
    # Bounded metadata-only query; no archives are loaded. A hint, not a complete historical audit.
    result=set()
    for m in GeneratedPaper.objects.order_by('-pk').values_list('metadata',flat=True)[:200]:
        result.update(x for x in m.get('question_ids',[]) if type(x) is int)
    return result


def reviewed_question(a,e,used):
    q=snapshot(a,e)
    q['recently_used']=e['id'] in used
    q['fallback']=bool(e.get('fallback'))
    return q


def review_page(a,draft,offset):
    entries=sorted(draft.selections,key=lambda e:e['slot']) if draft else []
    used=recent_used()
    return {'questions':[{'slot':e['slot'],'question':reviewed_question(a,e,used)} for e in entries[offset:offset+6]],'next':offset+6 if offset+6<len(entries) else None,'revision':draft.revision if draft else 0}


def data_body(request):
    if len(request.body)>500000: raise ValueError('Request too large.')
    d=json.loads(request.body)
    if not isinstance(d,dict): raise ValueError('Invalid request.')
    return d


def positive(value):
    if type(value) is int and 0<value<10**18:return value
    if isinstance(value,str) and value.isascii() and value.isdecimal() and 0<len(value)<19 and int(value)>0:return int(value)
    raise ValueError('Invalid identifier.')


def faculty_options(subject):
    return list(FacultyAccess.objects.filter(enabled=True,user__is_active=True,**{subject:True}).order_by('user__username').values('user_id','user__username'))


GET={'home','workspace','questions','selected','review','setup','final','completed','download','notifications'}
POST={'save','decision','create','reassign','generate','auto_fill','replace'}
@csrf_exempt
@never_cache
def endpoint(request, action):
    try: request.user=auth_user(request)
    except ValueError as exc: return error(str(exc),401)
    if not allowed(request.user): return error('Internal Paper Studio access denied.',403)
    if action not in GET|POST:return error('Unknown endpoint.',404)
    if request.method!=('GET' if action in GET else 'POST'):return error('Method not allowed.',405)
    try:
        d=data_body(request) if action in POST else request.GET
        if action=='home':
            rows=visible(request.user).order_by('-paper__exam_date','paper_id','start_number')
            if request.user.is_superuser:
                return JsonResponse({'role':'admin','assignments':[assignment_data(a) for a in rows[:200]],'history':[]})
            history=rows.filter(draft__status__in=('submitted','approved'))
            live=rows.exclude(draft__status__in=('submitted','approved'))
            return JsonResponse({'role':'faculty','assignments':[assignment_data(a) for a in live[:200]],'history':[assignment_data(a) for a in history[:200]]})
        if action=='notifications':
            qs=visible(request.user); notes=[]
            for a in qs.order_by('-paper__created_at','pk')[:50]:
                notes.append({'text':str(a.paper)+' · '+a.section+' · assigned to '+a.faculty.get_username(),'date':a.paper.created_at.isoformat()})
            ev=SectionEvent.objects.filter(assignment_id__in=qs.values('pk'),action__in=['submit','return','approve','reassign']).select_related('assignment__paper').order_by('-pk')[:50]
            for e in ev: notes.append({'text':str(e.assignment.paper)+' · '+e.assignment.section+' · '+e.action,'date':e.created_at.isoformat()})
            return JsonResponse({'notifications':sorted(notes,key=lambda x:x['date'],reverse=True)[:50]})
        if action=='setup':
            admin(request)
            return JsonResponse({'templates':[{'code':k,'label':v[0],'duration':v[1],'sections':sections(k)} for k,v in TEMPLATES.items()],'faculty':{s:faculty_options(s) for s in ('physics','chemistry','biology','mathematics')}})
        if action=='create':
            admin(request); code=d.get('template')
            if code not in TEMPLATES: raise ValueError('Invalid template.')
            form=RequestForm(d);parts=d.get('parts')
            if not isinstance(parts,dict):raise ValueError('Provide every subject assignment.')
            if any(not isinstance(parts.get(s['key']),dict) for s in sections(code)):raise ValueError('Missing subject assignment.')
            forms=[SectionForm(parts[s['key']],section=s) for s in sections(code)]
            if not form.is_valid() or not all(f.is_valid() for f in forms):return error('Check exam details, date, faculty and chapter instructions.')
            with transaction.atomic():
                paper=form.save(commit=False);paper.created_by=request.user;paper.duration=TEMPLATES[code][1];paper.save()
                for f in forms:
                    s=f.section;Assignment.objects.create(paper=paper,section=s['key'],subject=s['subject'],start_number=s['start'],count=s['count'],pattern=s['pattern'],**f.cleaned_data)
            return JsonResponse({'paper':paper.pk})
        if action in ('final','generate','completed','download'):
            admin(request)
            if action=='completed':
                versions=GeneratedPaper.objects.defer('archive').order_by('-pk')[:200]
                return JsonResponse({'versions':[{'id':v.pk,'title':v.metadata.get('title'),'date':v.metadata.get('date'),'batch':v.metadata.get('batch')} for v in versions],'files':final_papers.FILES})
            if action=='download':
                name=d.get('name')
                if name not in final_papers.LEGACY_FILES:raise ValueError('Invalid file.')
                response=final_papers.download(request,positive(d.get('id')),name)
                if response.status_code!=200:return error('Archive unavailable or corrupt.',response.status_code)
                if len(response.content)>40_000_000:return error('File too large for mobile download. Use the web dashboard.',413)
                return JsonResponse({'files':[{'name':f'Internal_{d.get("id")}_{name}','type':response['Content-Type'],'data':base64.b64encode(response.content).decode('ascii')}]})
            paper=get_object_or_404(PaperRequest,pk=positive(d.get('id')))
            if action=='generate':
                response=final_papers.generate(request,paper.pk)
                if response.status_code!=302:return error('Generation failed. Check approved sections, assets and Bookman font configuration in the admin web dashboard.',response.status_code)
            context=final_papers.context(paper)
            return JsonResponse({'title':str(paper),'ready':context['ready'],'reason':context['reason'],'font_ready':context['font']['exact'],'versions':[{'id':v.pk,'title':v.metadata.get('title'),'date':v.metadata.get('date')} for v in context['versions'][:50]],'files':final_papers.FILES})
        a=assignment_for(request,positive(d.get('id')))
        draft=SectionDraft.objects.filter(assignment=a).first()
        if action in ('auto_fill','replace'):
            from .auto_prepare import prepare
            try: return JsonResponse(prepare(request,a,d,replace=action=='replace'))
            except ValueError as exc: return error(str(exc))
        if action=='workspace':
            return JsonResponse({'assignment':assignment_data(a),**catalog(a),'selections':[{k:e.get(k) for k in ('slot','id','fallback','visual_checked','application_checked','chapter','topic')} for e in draft.selections] if draft else [],'faculty':faculty_options(a.subject) if request.user.is_superuser else []})
        if action=='questions':
            chapters=ids(d,'chapter');topics=ids(d,'topic');after=ids(d,'after');difficulty=d.get('difficulty','');kind=d.get('kind','')
            if len(after)>1 or difficulty not in ('','easy','moderate','hard') or kind not in ('','mcq','assertion-reason','statement','matching','graph','diagram'):raise ValueError('Invalid filter.')
            if not chapters or not topics:return JsonResponse({'questions':[],'next':None})
            qs=Question.objects.filter(active=True,subtopic__chapter__subject=a.subject,subtopic__chapter_id__in=chapters,subtopic_id__in=topics)
            if after:qs=qs.filter(pk__gt=after[0])
            if difficulty:qs=qs.filter(difficulty=difficulty)
            if kind in ('graph','diagram'):qs=qs.filter(question_visual=kind)
            elif kind:
                qs=qs.filter(question_kind=kind)
                if kind=='mcq':qs=qs.filter(question_visual='')
            search=d.get('q','').strip()[:150]
            if search:qs=qs.filter(Q(structured__stem__icontains=search)|Q(subtopic__name__icontains=search))
            used=recent_used();rows=list(qs.select_related('subtopic__chapter').order_by('pk')[:7]);out=[]
            for q in rows[:6]:
                r=preview(q);r['recently_used']=q.pk in used;out.append(r)
            return JsonResponse({'questions':out,'next':rows[5].pk if len(rows)>6 else None})
        if action=='review':
            offset=d.get('offset','0')
            if not offset.isascii() or not offset.isdecimal() or len(offset)>4:raise ValueError('Invalid offset.')
            return JsonResponse(review_page(a,draft,int(offset)))
        if action=='selected':
            slot=d.get('slot','')
            if not slot.isdecimal() or not draft:raise Http404
            e=next((e for e in draft.selections if e['slot']==int(slot)),None)
            if e is None:raise Http404
            return JsonResponse({'question':reviewed_question(a,e,recent_used()),'revision':draft.revision})
        if action=='save':return workflow.save(request,a.pk)
        if action=='decision':
            admin(request);request.POST=QueryDict('',mutable=True);request.POST.update({k:str(d.get(k,'')) for k in ('action','revision','comment')})
            response=workflow.decision(request,a.pk)
            return JsonResponse({'ok':True}) if response.status_code==302 else response
        if action=='reassign':
            admin(request);request.POST=QueryDict('',mutable=True);request.POST.update({k:str(d.get(k,'')) for k in ('faculty','mode','reason','original','revision')})
            response=reassignment.reassign(request,a.pk)
            return JsonResponse({'ok':True}) if response.status_code==302 else error('Reassignment refused. Check permissions, status and revision.')
    except PermissionDenied:return error('Access denied.',403)
    except Http404:return error('Not found.',404)
    except (ValueError,TypeError,KeyError,UnicodeDecodeError,IntegrityError) as exc:return error('Invalid request or conflicting data. Review and retry.')
    return error('Unknown action.',404)

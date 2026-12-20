"""Superuser-only finalization and immutable downloads."""
import hashlib
import json
from io import BytesIO
from zipfile import ZipFile, BadZipFile
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import HttpResponse, Http404
from django.shortcuts import get_object_or_404, render, redirect
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST
from django.utils.http import content_disposition_header
from .models import PaperRequest, Assignment, SectionDraft, GeneratedPaper
from .patterns import sections, TEMPLATES
from .rendering import render_archive, FILES, LEGACY_FILES
from paper_builder.typography import font_status


def admin_only(request):
    if not request.user.is_active or not request.user.is_superuser: raise PermissionDenied


def collect(paper):
    """Require the complete template, all sections approved, unique questions and continuous numbering."""
    specs=sections(paper.template)
    assignments=list(Assignment.objects.filter(paper=paper).select_related('faculty').order_by('start_number'))
    if len(assignments)!=len(specs) or paper.duration!=TEMPLATES[paper.template][1]: raise ValueError('Exam does not match its template.')
    data=[];used=set()
    for a,s in zip(assignments,specs):
        if (a.section,a.subject,a.start_number,a.count,a.pattern)!=(s['key'],s['subject'],s['start'],s['count'],s['pattern']): raise ValueError('Invalid section pattern: '+a.section)
        d=SectionDraft.objects.filter(assignment=a).first()
        if not d or d.status!='approved': raise ValueError('Every section must be approved. Waiting for '+a.section+'.')
        entries=d.selections
        if not isinstance(entries,list) or len(entries)!=a.count or any(not isinstance(e,dict) for e in entries): raise ValueError('Invalid approved selection count.')
        if any(type(e.get('slot')) is not int for e in entries) or sorted(e['slot'] for e in entries)!=list(range(a.count)): raise ValueError('Missing or repeated question slot.')
        for e in entries:
            if type(e.get('id')) is not int or e['id']<=0 or e['id'] in used or type(e.get('answer')) is not int or e['answer'] not in (1,2,3,4): raise ValueError('Duplicate question or invalid approved answer.')
            used.add(e['id'])
        data.append({'assignment':a.pk,'section':a.section,'start':a.start_number,'count':a.count,'revision':d.revision,'selections':sorted(entries,key=lambda e:e['slot'])})
    payload={'paper':paper.pk,'template':paper.template,'number':paper.test_number,'batch':paper.batch,'date':str(paper.exam_date),'duration':paper.duration,'sections':data,'renderer':10}
    digest=hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    return data,digest


def context(paper,error=''):
    try: _,digest=collect(paper);ready=True;reason=''
    except (ValueError,KeyError,TypeError) as exc: ready=False;reason=str(exc);digest=None
    return {'paper':paper,'assignments':Assignment.objects.filter(paper=paper).select_related('faculty','draft'),'ready':ready,'reason':reason,'error':error,'font':font_status(),'versions':paper.generated_versions.defer('archive'),'current':paper.generated_versions.defer('archive').filter(fingerprint=digest).first() if digest else None,'files':FILES,'legacy_files':LEGACY_FILES}

@login_required
@never_cache
@require_GET
def final_page(request,pk):
    admin_only(request);paper=get_object_or_404(PaperRequest,pk=pk)
    return render(request,'internal_papers/final.html',context(paper))

@login_required
@never_cache
@require_POST
def generate(request,pk):
    admin_only(request);paper=get_object_or_404(PaperRequest,pk=pk)
    try:
        with transaction.atomic():
            paper=PaperRequest.objects.select_for_update().get(pk=pk)
            data,digest=collect(paper)
            old=GeneratedPaper.objects.defer('archive').filter(paper=paper,fingerprint=digest).first()
        if old: return redirect('internal_papers:final',pk=pk)
        archive,metadata=render_archive(paper,data)
        metadata['sections']=[{k:v for k,v in s.items() if k!='selections'} for s in data]
        metadata['question_ids']=[e['id'] for s in data for e in s['selections']]
        metadata['title']=f'{paper.get_template_display()} {paper.test_number}'
        metadata['date']=str(paper.exam_date);metadata['batch']=paper.batch
        with transaction.atomic():
            locked=PaperRequest.objects.select_for_update().get(pk=pk)
            _,current=collect(locked)
            if current!=digest: raise ValueError('Approved paper changed while rendering. Review and retry.')
            GeneratedPaper.objects.get_or_create(paper=locked,fingerprint=digest,defaults={'generated_by':request.user,'archive':archive,'archive_sha256':hashlib.sha256(archive).hexdigest(),'metadata':metadata})
        return redirect('internal_papers:final',pk=pk)
    except (ValueError,KeyError,TypeError,OSError,RuntimeError) as exc:
        # Do not reveal storage paths or raw service error details to the browser.
        import logging
        logging.getLogger(__name__).warning('Internal paper generation failed for %s',pk,exc_info=True)
        message=str(exc) if isinstance(exc,ValueError) else 'A question asset or document could not be rendered. Check server logs; no final version was saved.'
        return render(request,'internal_papers/final.html',context(paper,message),status=400)
    except Exception:
        import logging
        logging.getLogger(__name__).exception('Unexpected internal export error for %s',pk)
        return render(request,'internal_papers/final.html',context(paper,'Rendering failed. Check server logs; no final version was saved.'),status=500)

@login_required
@never_cache
@require_GET
def download(request,pk,name=None):
    admin_only(request);obj=get_object_or_404(GeneratedPaper,pk=pk)
    raw=bytes(obj.archive)
    if hashlib.sha256(raw).hexdigest()!=obj.archive_sha256: return HttpResponse('Archive integrity check failed.',status=409)
    if name is not None and name not in obj.metadata.get("files", LEGACY_FILES): raise Http404
    prefix=f"{obj.metadata.get('title','Paper').replace(' ','_')}_{obj.metadata.get('date','')}_v{obj.pk}"
    if name:
        try:
            with ZipFile(BytesIO(raw)) as z: raw=z.read(name)
        except (BadZipFile,KeyError): return HttpResponse('Archive integrity check failed.',status=409)
        kind='application/pdf' if name.endswith('.pdf') else 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        filename=prefix+'_'+name
    else: kind='application/zip';filename=prefix+'.zip'
    response=HttpResponse(raw,content_type=kind);response['Content-Disposition']=content_disposition_header(True,filename)
    response['X-Content-Type-Options']='nosniff';return response

@login_required
@never_cache
@require_GET
def completed(request):
    admin_only(request)
    versions=GeneratedPaper.objects.select_related('paper','generated_by').defer('archive')[:200]
    return render(request,'internal_papers/completed.html',{'versions':versions})

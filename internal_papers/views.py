from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction, IntegrityError
from django.shortcuts import render,redirect,get_object_or_404
from django.views.decorators.http import require_http_methods
from django.views.decorators.cache import never_cache
from .models import FacultyAccess,PaperRequest,Assignment
from .forms import RequestForm,SectionForm
from .patterns import TEMPLATES,sections

def allowed(user):
    return user.is_authenticated and user.is_active and (user.is_superuser or FacultyAccess.objects.filter(user=user,enabled=True).exists())

@login_required
@never_cache
@require_http_methods(['GET'])
def home(request):
    if not allowed(request.user): raise PermissionDenied
    qs=Assignment.objects.select_related('paper','faculty')
    if not request.user.is_superuser:
        qs=qs.filter(faculty=request.user)
        grant=FacultyAccess.objects.get(user=request.user)
        qs=qs.filter(subject__in=[s for s in ('physics','chemistry','biology','mathematics') if getattr(grant,s)])
    qs=qs.order_by('-paper__exam_date','paper_id','start_number')
    history=qs.filter(draft__status__in=('submitted','approved')) if not request.user.is_superuser else qs.none()
    live=qs.exclude(draft__status__in=('submitted','approved')) if not request.user.is_superuser else qs
    return render(request,'internal_papers/home.html',{'assignments':live[:200],'history':history[:200]})

@login_required
@never_cache
@require_http_methods(['GET','POST'])
def create(request):
    if not request.user.is_active or not request.user.is_superuser: raise PermissionDenied
    code=request.POST.get('template') if request.method=='POST' else request.GET.get('template','')
    if not code and request.method=='GET':
        return render(request,'internal_papers/create.html',{'templates':[(k,v[0]) for k,v in TEMPLATES.items()]})
    if code not in TEMPLATES: raise PermissionDenied
    specs=sections(code)
    form=RequestForm(request.POST if request.method=='POST' else None,initial={'template':code})
    # The template is chosen via GET first; prevent editing it in the POST form.
    from django import forms
    form.fields['template'].widget=forms.HiddenInput()
    parts=[SectionForm(request.POST if request.method=='POST' else None,prefix=s['key'],section=s) for s in specs]
    if request.method=='POST':
        valid=form.is_valid()
        for part in parts: valid=part.is_valid() and valid
        if valid:
            try:
                with transaction.atomic():
                    paper=form.save(commit=False);paper.created_by=request.user;paper.duration=TEMPLATES[code][1];paper.save()
                    for part in parts:
                        s=part.section
                        Assignment.objects.create(paper=paper,section=s['key'],subject=s['subject'],start_number=s['start'],count=s['count'],pattern=s['pattern'],**part.cleaned_data)
                return redirect('internal_papers:home')
            except IntegrityError:
                form.add_error(None,'This examination already exists or an assignment changed. Review and retry.')
    return render(request,'internal_papers/create.html',{'form':form,'parts':parts,'templates':[(k,v[0]) for k,v in TEMPLATES.items()],'code':code,'duration':TEMPLATES[code][1]})

"""Reassign unfinished sections, preserving or clearing drafts explicitly."""
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .models import Assignment, PaperRequest, SectionDraft
from .workflow import event

class ReassignForm(forms.Form):
    faculty = forms.ModelChoiceField(queryset=get_user_model().objects.none())
    mode = forms.ChoiceField(choices=[('keep','Transfer saved draft'),('clear','Start a fresh draft')])
    reason = forms.CharField(max_length=1000, widget=forms.Textarea(attrs={'rows':3}))
    original = forms.IntegerField(widget=forms.HiddenInput)
    revision = forms.IntegerField(widget=forms.HiddenInput)
    def __init__(self,*args,assignment,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['faculty'].queryset=get_user_model().objects.filter(is_active=True,internal_paper_access__enabled=True,**{'internal_paper_access__'+assignment.subject:True}).exclude(pk=assignment.faculty_id).order_by('username')

@login_required
@never_cache
@require_http_methods(['GET','POST'])
def reassign(request,pk):
    if not request.user.is_active or not request.user.is_superuser: raise PermissionDenied
    a=get_object_or_404(Assignment.objects.select_related('paper','faculty'),pk=pk)
    with transaction.atomic():
        PaperRequest.objects.select_for_update().get(pk=a.paper_id)
        a=Assignment.objects.select_for_update().get(pk=pk)
        d=SectionDraft.objects.filter(assignment=a).first()
        locked=bool(d and d.status not in ('draft','returned'))
        form=ReassignForm(request.POST if request.method=='POST' else None,assignment=a,initial={'original':a.faculty_id,'revision':d.revision if d else 0,'mode':'keep'})
        if request.method=='POST' and form.is_valid():
            if locked: form.add_error(None,'Return the submitted or approved section for correction before reassigning.')
            elif form.cleaned_data['original']!=a.faculty_id or form.cleaned_data['revision']!=(d.revision if d else 0): form.add_error(None,'Assignment changed. Reload before reassigning.')
            else:
                old=a.faculty_id; new=form.cleaned_data['faculty']; reason=form.cleaned_data['reason']
                if d is None: d=SectionDraft(assignment=a,updated_by=request.user)
                d.revision+=1; d.updated_by=request.user; d.comment=f'Faculty reassignment: user {old} to user {new.pk}. {reason}'
                d.save();event(a,d,request.user,'reassign_before')
                if form.cleaned_data['mode']=='clear': d.selections=[]
                d.status='draft'; d.revision+=1; d.save()
                a.faculty=new;a.save(update_fields=['faculty']);event(a,d,request.user,'reassign')
                return redirect('internal_papers:home')
    return render(request,'internal_papers/reassign.html',{'a':a,'form':form,'locked':locked})

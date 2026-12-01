from django import forms
from django.contrib.auth import get_user_model
from .models import PaperRequest
from .patterns import sections

class RequestForm(forms.ModelForm):
    batch = forms.ChoiceField(choices=[('','Select batch'),('Long Term','Long Term'),('PUC 1','PUC 1')])
    test_number = forms.IntegerField(min_value=1,max_value=1000000)
    class Meta:
        model=PaperRequest
        fields=['template','test_number','batch','exam_date','deadline','instructions']
        widgets={'exam_date':forms.DateInput(attrs={'type':'date'}),'deadline':forms.DateTimeInput(attrs={'type':'datetime-local'},format='%Y-%m-%dT%H:%M'),'instructions':forms.Textarea(attrs={'rows':3})}

class SectionForm(forms.Form):
    faculty = forms.ModelChoiceField(queryset=get_user_model().objects.none())
    chapters = forms.CharField(max_length=4000,widget=forms.Textarea(attrs={'rows':3,'placeholder':'Enter chapter names in your own words'}))
    topics = forms.CharField(required=False,max_length=8000,widget=forms.Textarea(attrs={'rows':4,'placeholder':'Enter topics, portions, exclusions or full chapter'}))
    def __init__(self,*args,section,**kwargs):
        super().__init__(*args,**kwargs)
        self.section=section
        self.fields['faculty'].queryset=get_user_model().objects.filter(is_active=True,internal_paper_access__enabled=True,**{'internal_paper_access__'+section['subject']:True}).order_by('username')

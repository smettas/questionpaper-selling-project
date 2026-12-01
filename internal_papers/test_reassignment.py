from django.urls import reverse
from .test_workspace import WorkspaceTests
from .models import SectionDraft, SectionEvent, FacultyAccess

class ReassignmentTests(WorkspaceTests):
    def test_transfer_and_revoke(self):
        d=SectionDraft.objects.create(assignment=self.a,updated_by=self.faculty,selections=[{'id':1}],revision=1)
        url=reverse('internal_papers:reassign',args=[self.a.pk])
        payload={'faculty':self.other.pk,'mode':'keep','reason':'Lecturer absent','original':self.faculty.pk,'revision':1}
        self.client.force_login(self.faculty)
        self.assertEqual(self.client.post(url,payload).status_code,403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(url,payload).status_code,302)
        self.a.refresh_from_db();d.refresh_from_db()
        self.assertEqual(self.a.faculty_id,self.other.pk);self.assertEqual(d.selections,[{'id':1}]);self.assertEqual(d.revision,3)
        self.assertEqual(SectionEvent.objects.filter(assignment=self.a).count(),2)
        self.client.force_login(self.faculty);self.assertEqual(self.client.get(self.url).status_code,403)
        self.client.force_login(self.other);self.assertEqual(self.client.get(self.url).status_code,200)
    def test_locked_and_ineligible(self):
        d=SectionDraft.objects.create(assignment=self.a,updated_by=self.faculty,status='approved',revision=1)
        url=reverse('internal_papers:reassign',args=[self.a.pk]);self.client.force_login(self.admin)
        payload={'faculty':self.other.pk,'mode':'clear','reason':'Absent','original':self.faculty.pk,'revision':1}
        self.assertEqual(self.client.post(url,payload).status_code,200)
        self.a.refresh_from_db();self.assertEqual(self.a.faculty_id,self.faculty.pk)
        d.status='returned';d.save();FacultyAccess.objects.filter(user=self.other).update(enabled=False)
        self.assertEqual(self.client.post(url,payload).status_code,200)
        self.a.refresh_from_db();self.assertEqual(self.a.faculty_id,self.faculty.pk)
    def test_clear_preserves_prior_event(self):
        d=SectionDraft.objects.create(assignment=self.a,updated_by=self.faculty,selections=[{'id':1}],revision=1)
        self.client.force_login(self.admin)
        url=reverse('internal_papers:reassign',args=[self.a.pk])
        payload={'faculty':self.other.pk,'mode':'clear','reason':'Fresh paper','original':self.faculty.pk,'revision':1}
        self.assertEqual(self.client.post(url,payload).status_code,302)
        d.refresh_from_db();self.assertEqual(d.selections,[])
        self.assertEqual(SectionEvent.objects.get(assignment=self.a,action='reassign_before').selections,[{'id':1}])

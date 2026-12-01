from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.db.models.deletion import ProtectedError
from django.db import transaction
from django.test import Client, TestCase
from django.urls import reverse
from .models import FacultyAccess, ProtectedSuperuser

class Phase3BTests(TestCase):
    def setUp(self):
        U=get_user_model(); self.password='Example-Only-Strong-Password-123'
        self.primary=U.objects.create_superuser(username='primary',password=self.password)
        self.other_admin=U.objects.create_superuser(username='otheradmin',password=self.password)
        self.faculty=U.objects.create_user(username='faculty',password=self.password)
        self.public=U.objects.create_user(username='public',password=self.password)
        FacultyAccess.objects.create(user=self.faculty,physics=True)
    def test_protection(self):
        call_command('protect_internal_superuser',username='primary',apply=True)
        with self.assertRaises(ProtectedError), transaction.atomic(): self.primary.delete()
        self.primary.is_active=False
        with self.assertRaises(PermissionDenied), transaction.atomic(): self.primary.save()
        self.primary.refresh_from_db(); self.primary.is_superuser=False
        with self.assertRaises(PermissionDenied), transaction.atomic(): self.primary.save()
        self.primary.refresh_from_db()
        with self.assertRaises(PermissionDenied), transaction.atomic(): ProtectedSuperuser.objects.get(pk=1).delete()
        self.client.force_login(self.other_admin)
        url=reverse('admin:auth_user_change',args=[self.primary.pk])
        # View-only access may be allowed, but writing must be denied.
        self.assertEqual(self.client.post(url,{'is_active':False}).status_code,403)
        self.assertEqual(self.client.get(reverse('admin:auth_user_delete',args=[self.primary.pk])).status_code,403)
    def test_mobile_capability(self):
        from django.core import signing
        from native_api.views import AUTH_SALT
        url='/api/mobile/v1/internal-access/'
        self.assertEqual(self.client.get(url).status_code,401)
        def status(user):
            token=signing.dumps({'uid':user.pk,'auth':user.get_session_auth_hash()},salt=AUTH_SALT)
            return self.client.get(url,HTTP_AUTHORIZATION='Bearer '+token).json()
        self.assertEqual(status(self.primary),{'enabled':True,'role':'admin'})
        self.assertEqual(status(self.faculty),{'enabled':True,'role':'faculty'})
        self.assertEqual(status(self.public),{'enabled':False,'role':None})
        FacultyAccess.objects.filter(user=self.faculty).update(enabled=False)
        self.assertFalse(status(self.faculty)['enabled'])
    def test_browser_session_and_csrf(self):
        c=Client(enforce_csrf_checks=True);url='/api/mobile/v1/internal-browser/'
        self.assertEqual(c.post(url,{'username':'faculty','password':self.password}).status_code,403)
        self.assertEqual(c.get(url).status_code,200)
        csrf=c.cookies['csrftoken'].value
        self.assertEqual(c.post(url,{'username':'public','password':self.password,'csrfmiddlewaretoken':csrf}).status_code,200)
        self.assertNotIn('_auth_user_id',c.session)
        self.assertEqual(c.post(url,{'username':'faculty','password':self.password,'csrfmiddlewaretoken':csrf}).status_code,302)
        self.assertEqual(c.get(reverse('internal_papers:home')).status_code,200)
        self.assertEqual(c.get(reverse('internal_papers:create')).status_code,403)
        csrf=c.cookies['csrftoken'].value
        self.assertEqual(c.post('/api/mobile/v1/internal-browser-logout/',{'csrfmiddlewaretoken':csrf}).status_code,302)
        self.assertNotIn('_auth_user_id',c.session)

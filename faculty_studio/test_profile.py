import json
from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Paper,Wallet,Profile
class ProfileTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user('profile-teacher',email='t@example.com',password='LongPassword123!');self.wallet=Wallet.objects.create(user=self.user);self.client.force_login(self.user)
        other=get_user_model().objects.create_user('someone-else');w=Wallet.objects.create(user=other)
        Paper.objects.create(owner=self.user,wallet=self.wallet,fingerprint='a',title='One',count=30,charged=30,files=[])
        Paper.objects.create(owner=self.user,wallet=self.wallet,fingerprint='b',title='Two',count=45,charged=45,files=[])
        Paper.objects.create(owner=other,wallet=w,fingerprint='c',title='Not mine',count=99,charged=99,files=[])
    def post(self,action,data):return self.client.post('/studio/api/'+action+'/',json.dumps(data),content_type='application/json')
    def test_dashboard_has_account_and_own_totals(self):
        r=self.client.get('/studio/api/dashboard/').json()
        self.assertEqual(r['account']['username'],'profile-teacher');self.assertEqual(r['account']['email'],'t@example.com')
        self.assertEqual(r['totals']['papers'],2);self.assertEqual(r['totals']['questions'],75);self.assertEqual(r['totals']['this_month'],2)
    def test_save_academy(self):
        r=self.post('profile-save',{'academy':'  OJAS Academy  '});self.assertEqual(r.status_code,200);self.assertEqual(r.json()['academy'],'OJAS Academy')
        self.assertEqual(Profile.objects.get(user=self.user).academy,'OJAS Academy')
        self.assertEqual(self.client.get('/studio/api/dashboard/').json()['account']['academy'],'OJAS Academy')
        self.assertEqual(self.post('profile-save',{'academy':'x'*151}).status_code,400)
        self.client.logout();self.assertEqual(self.post('profile-save',{'academy':'A'}).status_code,401)

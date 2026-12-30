from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient
from .models import AccountDeletionRequest, PlayerReport, Wallet, Room, QuickMatchGate

class AccountSafetyTests(TestCase):
    reports='/api/account/reports/'
    deletion='/api/account/deletion-request/'
    def setUp(self):
        cache.clear()
        U=get_user_model()
        self.a=U.objects.create_user(username='safety_a',password='FixturePassword!3')
        self.b=U.objects.create_user(username='safety_b',password='FixturePassword!4')
        self.c=APIClient(); self.c.force_authenticate(self.a)
    def tearDown(self):
        cache.clear()
    def test_authenticated_only(self):
        self.c.force_authenticate(None)
        for path in (self.reports,self.deletion):
            self.assertIn(self.c.get(path).status_code,(401,403))
    def test_report_privacy_and_deduplication(self):
        payload={'user_id':self.b.pk,'reason':'abuse','detail':'Test incident'}
        r=self.c.post(self.reports,payload,format='json')
        self.assertEqual(r.status_code,201)
        self.assertNotIn('detail',r.data)
        self.assertEqual(self.c.post(self.reports,payload,format='json').data['id'],r.data['id'])
        self.assertEqual(PlayerReport.objects.count(),1)
        self.assertEqual(len(self.c.get(self.reports).data),1)
        self.c.force_authenticate(self.b)
        self.assertEqual(self.c.get(self.reports).data,[])
    def test_report_invalid_self_and_reason(self):
        self.assertEqual(self.c.post(self.reports,{'user_id':self.a.pk,'reason':'abuse'}).status_code,400)
        self.assertEqual(self.c.post(self.reports,{'user_id':self.b.pk,'reason':'invalid'}).status_code,400)
    def test_deletion_request_requires_password_and_explicit_confirmation(self):
        self.assertEqual(self.c.get(self.deletion).data['state'],'none')
        payload={'action':'request','password':'FixturePassword!3','confirmation':'DELETE'}
        self.assertEqual(self.c.post(self.deletion,{**payload,'confirmation':'CANCEL'}).status_code,400)
        self.assertEqual(self.c.post(self.deletion,{**payload,'password':'wrong'}).status_code,403)
        self.assertFalse(AccountDeletionRequest.objects.exists())
        r=self.c.post(self.deletion,payload)
        self.assertEqual(r.status_code,200)
        self.assertFalse(r.data['automatic_erasure'])
        self.assertEqual(r.data['state'],'pending')
        self.assertNotIn('password',r.data)
    def test_request_cancel_and_existing_data_preserved(self):
        Wallet.objects.create(user=self.a,balance=5000)
        room=Room.objects.create(owner=self.a,name='Existing room',capacity=2)
        room.members.add(self.a,self.b)
        payload={'action':'request','password':'FixturePassword!3','confirmation':'DELETE'}
        self.c.post(self.deletion,payload)
        self.c.post(self.deletion,payload)
        self.assertEqual(AccountDeletionRequest.objects.count(),1)
        self.assertEqual(self.c.get(self.deletion).data['state'],'pending')
        self.c.force_authenticate(self.b)
        self.assertEqual(self.c.get(self.deletion).data['state'],'none')
        self.c.force_authenticate(self.a)
        r=self.c.post(self.deletion,{'action':'cancel','password':'FixturePassword!3','confirmation':'CANCEL'})
        self.assertEqual(r.data['state'],'cancelled')
        self.assertEqual(Wallet.objects.get(user=self.a).balance,5000)
        self.assertTrue(Room.objects.filter(pk=room.pk,members=self.a).exists())
        self.a.refresh_from_db()
        self.assertTrue(self.a.is_active)
    def test_quick_match_gate_shared_for_capacity(self):
        url='/api/matchmaking/'
        self.assertEqual(self.c.post(url,{'capacity':2}).status_code,201)
        self.c.force_authenticate(self.b)
        self.assertEqual(self.c.post(url,{'capacity':2}).status_code,200)
        self.assertEqual(QuickMatchGate.objects.filter(capacity=2).count(),1)

from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from .models import Wallet, CoinTransaction
class BackendTests(APITestCase):
    def setUp(self):
        for name in ['alice','bob','eve']:
            r=self.client.post('/api/auth/register/',{'username':name,'password':'Strong-secret-839!','display_name':name},format='json'); self.assertEqual(r.status_code,201)
        self.a,self.b,self.e=[get_user_model().objects.get(username=n) for n in ['alice','bob','eve']]
        self.client.force_authenticate(self.a)
    def test_wallet(self):
        self.assertEqual(self.client.get('/api/wallet/').data['balance'],5000)
        self.assertEqual(self.client.post('/api/wallet/daily/').data['balance'],5500)
        self.assertEqual(self.client.post('/api/wallet/daily/').status_code,409)
        self.assertEqual(CoinTransaction.objects.filter(wallet__user=self.a).count(),2)
    def test_login(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get('/api/wallet/').status_code,401)
        r=self.client.post('/api/auth/login/',{'username':'alice','password':'Strong-secret-839!'},format='json'); self.assertIn('access',r.data)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer '+r.data['access'])
        self.assertEqual(self.client.get('/api/me/').data['username'],'alice')
    def test_friend_and_message(self):
        data={'user_id':self.b.pk,'text':'Nice shot!'}
        self.assertEqual(self.client.post('/api/messages/',data).status_code,403)
        r=self.client.post('/api/friends/',{'user_id':self.b.pk}); pk=r.data['id']
        self.assertEqual(self.client.post(f'/api/friends/{pk}/accept/').status_code,404)
        self.client.force_authenticate(self.b); self.assertEqual(self.client.post(f'/api/friends/{pk}/accept/').status_code,200)
        self.client.force_authenticate(self.a); self.assertEqual(self.client.post('/api/messages/',data).status_code,201)
        self.client.force_authenticate(self.e); self.assertEqual(self.client.get('/api/messages/').data,[])
        self.client.force_authenticate(self.b); self.client.post('/api/block/',{'user_id':self.a.pk})
        self.client.force_authenticate(self.a); self.assertEqual(self.client.post('/api/messages/',data).status_code,403)
    def test_rooms(self):
        r=self.client.post('/api/rooms/',{'name':'Practice','capacity':2}); pk=r.data['id']
        self.client.force_authenticate(self.b); self.assertEqual(self.client.post(f'/api/rooms/{pk}/join/').status_code,200)
        self.assertEqual(self.client.post(f'/api/rooms/{pk}/matches/').status_code,403)
        self.client.force_authenticate(self.e); self.assertEqual(self.client.post(f'/api/rooms/{pk}/join/').status_code,409)
        self.assertEqual(self.client.get(f'/api/rooms/{pk}/matches/').status_code,404)
        self.client.force_authenticate(self.a); self.assertEqual(self.client.post(f'/api/rooms/{pk}/matches/').status_code,201)

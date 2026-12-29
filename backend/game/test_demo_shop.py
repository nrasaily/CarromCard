from unittest.mock import patch
from uuid import uuid4
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase
from .models import Wallet, CoinTransaction

@override_settings(DEBUG=True)
class DemoPurchaseTests(APITestCase):
    def setUp(self):
        self.env=patch.dict('os.environ', {'CARROM_DEMO_PURCHASES':'1'}); self.env.start(); self.addCleanup(self.env.stop)
        self.a=get_user_model().objects.create_user(username='buyer')
        self.b=get_user_model().objects.create_user(username='other')
        self.client.force_authenticate(self.a)
        self.url='/api/shop/purchases/'
        self.data={'package':'coins-2000','request_id':str(uuid4())}
    def test_catalog(self):
        r=self.client.get('/api/shop/catalog/'); self.assertEqual(r.status_code,200); self.assertEqual(len(r.data['packages']),6); self.assertTrue(r.data['enabled'])
    def test_credit_and_retry(self):
        r=self.client.post(self.url,self.data,format='json'); self.assertEqual(r.status_code,201); self.assertEqual(r.data['balance'],7000)
        r=self.client.post(self.url,self.data,format='json'); self.assertEqual(r.status_code,200); self.assertTrue(r.data['duplicate']); self.assertEqual(r.data['balance'],7000)
        self.assertEqual(CoinTransaction.objects.filter(wallet__user=self.a,kind='demo_purchase').count(),1)
    def test_conflict(self):
        self.client.post(self.url,self.data,format='json'); r=self.client.post(self.url,{**self.data,'package':'coins-6000'},format='json'); self.assertEqual(r.status_code,409); self.assertEqual(Wallet.objects.get(user=self.a).balance,7000)
    def test_client_amount_ignored(self):
        r=self.client.post(self.url,{**self.data,'coins':999999,'charge_cents':999},format='json'); self.assertEqual(r.data['coins'],2000); self.assertEqual(r.data['charge_cents'],0)
    def test_invalid(self):
        self.assertEqual(self.client.post(self.url,{**self.data,'package':'fake'},format='json').status_code,400)
        self.assertEqual(self.client.post(self.url,{**self.data,'request_id':'bad'},format='json').status_code,400)
    def test_private_history(self):
        self.client.post(self.url,self.data,format='json'); self.assertEqual(len(self.client.get(self.url).data),1)
        self.client.force_authenticate(self.b); self.assertEqual(self.client.get(self.url).data,[])
    def test_authentication(self):
        self.client.force_authenticate(None); self.assertEqual(self.client.post(self.url,self.data,format='json').status_code,401)
    @override_settings(DEBUG=False)
    def test_production_disabled(self):
        self.assertEqual(self.client.post(self.url,self.data,format='json').status_code,403)
    def test_opt_in_required(self):
        with patch.dict('os.environ',{'CARROM_DEMO_PURCHASES':'0'}):
            self.assertEqual(self.client.post(self.url,self.data,format='json').status_code,403)

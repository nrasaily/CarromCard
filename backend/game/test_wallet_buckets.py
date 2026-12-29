from unittest.mock import patch
from uuid import uuid4
from django.contrib.auth import get_user_model
from django.test import override_settings
from django.db import IntegrityError, transaction
from rest_framework.test import APITestCase
from .models import Wallet
from .services import welcome

@override_settings(DEBUG=True)
class WalletBucketsTests(APITestCase):
    def setUp(self):
        env=patch.dict('os.environ', {'CARROM_DEMO_PURCHASES':'1'}); env.start(); self.addCleanup(env.stop)
        self.user=get_user_model().objects.create_user(username='bucket_test')
        self.client.force_authenticate(self.user)
        self.data={'package':'coins-2000','request_id':str(uuid4())}
    def wallet(self):
        return self.client.get('/api/wallet/').data
    def test_welcome_is_free(self):
        w=self.wallet(); self.assertEqual((w['balance'],w['free_balance'],w['demo_purchased_balance'],w['purchased_balance']),(5000,5000,0,0))
    def test_demo_is_separate_and_retry_safe(self):
        self.assertEqual(self.client.post('/api/shop/purchases/',self.data,format='json').status_code,201)
        self.assertEqual(self.client.post('/api/shop/purchases/',self.data,format='json').status_code,200)
        w=self.wallet(); self.assertEqual((w['balance'],w['free_balance'],w['demo_purchased_balance'],w['purchased_balance']),(7000,5000,2000,0))
    def test_daily_is_free(self):
        self.client.post('/api/shop/purchases/',self.data,format='json')
        self.assertEqual(self.client.post('/api/wallet/daily/',{},format='json').status_code,200)
        w=self.wallet(); self.assertEqual((w['free_balance'],w['demo_purchased_balance'],w['purchased_balance']),(5500,2000,0))
    def test_client_cannot_claim_verified_coins(self):
        self.client.post('/api/shop/purchases/',{**self.data,'purchased_balance':99999},format='json')
        self.assertEqual(self.wallet()['purchased_balance'],0)
    def test_database_rejects_invalid_split(self):
        w=welcome(self.user)
        with self.assertRaises(IntegrityError):
            with transaction.atomic(): Wallet.objects.filter(pk=w.pk).update(demo_purchased_balance=5001)
    def test_production_demo_denied(self):
        with self.settings(DEBUG=False):
            self.assertEqual(self.client.post('/api/shop/purchases/',self.data,format='json').status_code,403)
        self.assertEqual(self.wallet()['purchased_balance'],0)

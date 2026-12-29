from uuid import uuid4
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase
from .models import Friendship, Wallet, Gift, Block
from .services import welcome

@override_settings(DEBUG=True)
class GiftTests(APITestCase):
    def setUp(self):
        env=patch.dict('os.environ',{'CARROM_DEMO_PURCHASES':'1'});env.start();self.addCleanup(env.stop)
        U=get_user_model();self.a=U.objects.create_user(username='gift_a');self.b=U.objects.create_user(username='gift_b');self.c=U.objects.create_user(username='gift_c')
        Friendship.objects.create(sender=self.a,recipient=self.b,accepted=True)
        self.client.force_authenticate(self.a)
        self.d={'recipient_id':self.b.pk,'gift':'rose','mode':'demo','request_id':str(uuid4())}
    def send(self,**kw): return self.client.post('/api/gifts/',{**self.d,**kw},format='json')
    def buy(self): self.assertEqual(self.client.post('/api/shop/purchases/',{'package':'coins-2000','request_id':str(uuid4())},format='json').status_code,201)
    def test_free_denied(self): self.assertEqual(self.send().status_code,409)
    def test_debit_retry(self):
        self.buy();self.assertEqual(self.send(cost=1).status_code,201);self.assertEqual(self.send().status_code,200)
        w=Wallet.objects.get(user=self.a);self.assertEqual((w.balance,w.demo_purchased_balance,w.purchased_balance),(6900,1900,0));self.assertEqual(Gift.objects.count(),1)
        self.assertEqual(w.entries.filter(kind='gift_demo').get().amount,-100)
    def test_conflict(self):
        self.buy();self.send();self.assertEqual(self.send(gift='heart').status_code,409)
    def test_friend_block(self):
        self.buy();self.assertEqual(self.send(recipient_id=self.c.pk).status_code,403);Block.objects.create(owner=self.b,target=self.a);self.assertEqual(self.send().status_code,403)
    def test_private_history(self):
        self.buy();self.send();self.client.force_authenticate(self.b);self.assertEqual(len(self.client.get('/api/gifts/').data),1);self.client.force_authenticate(self.c);self.assertEqual(self.client.get('/api/gifts/').data,[])
    def test_demo_disabled(self):
        self.buy()
        with self.settings(DEBUG=False): self.assertEqual(self.send().status_code,403)
        self.assertEqual(self.send(mode='verified').status_code,409)
    def test_verified(self):
        w=welcome(self.a);Wallet.objects.filter(pk=w.pk).update(balance=5200,purchased_balance=200)
        self.assertEqual(self.send(mode='verified').status_code,201);w.refresh_from_db();self.assertEqual((w.balance,w.purchased_balance),(5100,100))
    def test_auth(self):
        self.client.force_authenticate(None);self.assertEqual(self.client.get('/api/gifts/').status_code,401)

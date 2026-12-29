from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from django.core import signing
from .models import Friendship, Block
class RealtimeTests(APITestCase):
    def setUp(self):
        U=get_user_model(); self.a=U.objects.create_user(username='alice'); self.b=U.objects.create_user(username='bob'); self.c=U.objects.create_user(username='bobby')
        self.client.force_authenticate(self.a)
    def test_search_and_block(self):
        self.assertEqual(len(self.client.get('/api/players/search/?q=bo').data),2)
        Block.objects.create(owner=self.b,target=self.a)
        self.assertEqual(len(self.client.get('/api/players/search/?q=bo').data),1)
    def test_signal_permission(self):
        self.assertEqual(self.client.post('/api/signals/',{'user_id':self.b.pk,'kind':'call'}).status_code,403)
        Friendship.objects.create(sender=self.a,recipient=self.b,accepted=True)
        self.assertEqual(self.client.post('/api/signals/',{'user_id':self.b.pk,'kind':'call'}).status_code,202)
    def test_answer(self):
        Friendship.objects.create(sender=self.a,recipient=self.b,accepted=True)
        token=signing.dumps({'sender_id':self.a.pk,'recipient_id':self.b.pk,'kind':'call','nonce':'test-answer-v08'},salt='carrom.signal.v08')
        data={'token':token,'accept':True}
        self.assertEqual(self.client.post('/api/signals/respond/',data).status_code,403)
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.post('/api/signals/respond/',data).status_code,200)
        self.assertEqual(self.client.post('/api/signals/respond/',data).status_code,409)

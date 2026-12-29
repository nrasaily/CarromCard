from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient
from .models import Room, Friendship, Block, OnlineBoard
class PrivateRoomTests(TestCase):
    def setUp(self):
        cache.clear(); U=get_user_model(); self.a=U.objects.create_user(username='room_a'); self.b=U.objects.create_user(username='room_b'); self.c=U.objects.create_user(username='room_c'); self.client=APIClient(); self.client.force_authenticate(self.a)
    def tearDown(self): cache.clear()
    def make(self):
        r=self.client.post('/api/rooms/private/',{'name':'Public quick match','capacity':2},format='json'); self.assertEqual(r.status_code,201); return r.data
    def test_private_isolation(self):
        r=self.make(); self.client.force_authenticate(self.b)
        self.assertNotIn(r['id'],[x['id'] for x in self.client.get('/api/rooms/').data]); self.assertEqual(self.client.post(f"/api/rooms/{r['id']}/join/").status_code,404)
        q=self.client.post('/api/matchmaking/',{'capacity':2},format='json'); self.assertNotEqual(q.data['id'],r['id'])
        j=self.client.post('/api/rooms/join-code/',{'code':r['code']},format='json'); self.assertEqual(j.status_code,200); self.assertNotIn('code',j.data)
        self.client.force_authenticate(self.c); self.assertEqual(self.client.post('/api/rooms/join-code/',{'code':r['code']},format='json').status_code,409)
    def test_rotate_and_owner(self):
        r=self.make(); old=r['code']; url=f"/api/rooms/{r['id']}/rotate-code/"; new=self.client.post(url).data['code']; self.assertNotEqual(new,old)
        self.client.force_authenticate(self.b); self.assertEqual(self.client.post(url).status_code,404); self.assertEqual(self.client.post('/api/rooms/join-code/',{'code':old},format='json').status_code,404)
        self.assertEqual(self.client.post('/api/rooms/join-code/',{'code':new},format='json').status_code,200)
        self.client.force_authenticate(self.a); self.assertEqual(self.client.post(f"/api/rooms/{r['id']}/leave/").status_code,200); self.assertEqual(Room.objects.get(pk=r['id']).owner_id,self.b.pk)
    def test_block_and_resume(self):
        r=self.make(); Block.objects.create(owner=self.a,target=self.b); self.client.force_authenticate(self.b); self.assertEqual(self.client.post('/api/rooms/join-code/',{'code':r['code']},format='json').status_code,404)
        self.client.force_authenticate(self.a); OnlineBoard.objects.create(room_id=r['id'],state={}); self.assertEqual(self.client.post(f"/api/rooms/{r['id']}/leave/").status_code,409)
    def test_presence_privacy(self):
        Friendship.objects.create(sender=self.a,recipient=self.b,accepted=True); self.client.force_authenticate(self.b); self.assertEqual(self.client.post('/api/presence/',{'status':'busy'},format='json').status_code,200)
        self.client.force_authenticate(self.a); rows=self.client.get('/api/presence/friends/').data; self.assertEqual(len(rows),1); self.assertEqual(rows[0]['presence'],'busy'); cache.delete(f'carrom:presence:{self.b.pk}'); self.assertEqual(self.client.get('/api/presence/friends/').data[0]['presence'],'offline')
        Block.objects.create(owner=self.b,target=self.a); self.assertEqual(self.client.get('/api/presence/friends/').data,[])
    def test_auth(self):
        self.client.force_authenticate(None); self.assertIn(self.client.get('/api/rooms/mine/').status_code,(401,403))

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from .models import Room
class OnlineTest(TestCase):
    def test_two_player_match(self):
        U=get_user_model(); a=U.objects.create_user('a'); b=U.objects.create_user('b'); c=U.objects.create_user('c')
        room=Room.objects.create(owner=a,name='test',capacity=2); room.members.add(a,b)
        client=APIClient(); base=f'/api/rooms/{room.pk}/board/'
        client.force_authenticate(a); res=client.post(base); self.assertEqual(res.status_code,200); s=res.json(); self.assertEqual(len(s['hand']),7); self.assertNotIn('hands',s); self.assertEqual(len(s['coins']),19)
        client.post(base+'ready/'); client.force_authenticate(b); client.post(base+'ready/'); self.assertEqual(client.post(base+'shoot/',{'revision':0,'x':300,'angle':0,'power':65}).status_code,409)
        client.force_authenticate(a); res=client.post(base+'shoot/',{'revision':0,'x':300,'angle':0,'power':65}); self.assertEqual(res.status_code,200); self.assertEqual(res.json()['revision'],1); self.assertEqual(len(res.json()['coins']),19)
        self.assertEqual(client.post(base+'shoot/',{'revision':0,'x':300,'angle':0,'power':65}).status_code,409)
        client.force_authenticate(c); self.assertEqual(client.get(base).status_code,404)

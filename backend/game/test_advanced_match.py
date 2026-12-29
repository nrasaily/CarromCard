from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from .models import Room
from .online_match import initial, resolve

class AdvancedMatchTest(TestCase):
    def test_deals_and_turns(self):
        for n in range(2,9):
            s=initial(list(range(1,n+1)))
            self.assertEqual(len(s['deck']),52-n*(7 if n<=7 else 5))
            for i in range(n):
                self.assertEqual(s['turn'],i); resolve(s,[])
            self.assertEqual(s['turn'],0)
    def test_eight_players(self):
        users=[get_user_model().objects.create_user('advanced'+str(i)) for i in range(8)]
        room=Room.objects.create(owner=users[0],name='eight',capacity=8); room.members.add(*users[:7])
        c=APIClient(); c.force_authenticate(users[0]); url=f'/api/rooms/{room.pk}/board/'
        self.assertEqual(c.post(url).status_code,409); room.members.add(users[7])
        r=c.post(url); self.assertEqual(r.status_code,200); self.assertEqual(len(r.data['hand']),5); self.assertNotIn('hands',r.data)
        shot={'revision':0,'x':300,'angle':0,'power':5}
        for u in users[:7]: c.force_authenticate(u); self.assertEqual(c.post(url+'ready/').status_code,200)
        c.force_authenticate(users[0]); self.assertEqual(c.post(url+'shoot/',shot).status_code,409)
        c.force_authenticate(users[7]); c.post(url+'ready/'); c.force_authenticate(users[0]); self.assertEqual(c.post(url+'shoot/',shot).status_code,200)
        c.force_authenticate(users[1]); self.assertEqual(c.post(url+'shoot/',{**shot,'revision':1}).status_code,200)
    def test_public_queue(self):
        a,b=[get_user_model().objects.create_user('queue'+str(i)) for i in range(2)]
        c=APIClient(); c.force_authenticate(a); url='/api/matchmaking/'
        r=c.post(url,{'capacity':2}); self.assertEqual(r.status_code,201); pk=r.data['id']
        self.assertEqual(c.post(url,{'capacity':2}).data['id'],pk)
        c.force_authenticate(b); self.assertEqual(c.post(url,{'capacity':2}).data['id'],pk)
        self.assertEqual(Room.objects.get(pk=pk).members.count(),2)
        self.assertEqual(c.get('/api/matchmaking/leaderboard/').data,[])

from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from .models import Profile, Room, OnlineBoard, Block
class PlayerProfileTests(TestCase):
    def setUp(self):
        U=get_user_model(); self.a=U.objects.create_user(username='profile_a'); self.b=U.objects.create_user(username='profile_b')
        Profile.objects.create(user=self.a,display_name='Alpha',avatar_id='male_young_2')
        self.c=APIClient(); self.c.force_authenticate(self.a)
    def test_stats_and_privacy(self):
        room=Room.objects.create(owner=self.a,name='Stats',capacity=2)
        OnlineBoard.objects.create(room=room,state={'ids':[self.a.pk,self.b.pk],'winner':self.a.pk})
        r=self.c.get(f'/api/profiles/{self.a.pk}/'); self.assertEqual(r.status_code,200)
        self.assertEqual(r.data['wins'],1); self.assertEqual(r.data['win_rate'],100)
        self.assertEqual(set(r.data),{'player_id','display_name','avatar_id','played','wins','losses','win_rate'})
        self.assertEqual(self.c.get('/api/profiles/leaderboard/').data[0]['player_id'],self.a.pk)
        self.assertEqual(self.c.get(f'/api/profiles/{self.b.pk}/').data['losses'],1)
    def test_block(self):
        Block.objects.create(owner=self.b,target=self.a)
        self.assertEqual(self.c.get(f'/api/profiles/{self.b.pk}/').status_code,404)
    def test_auth(self):
        self.c.force_authenticate(None)
        self.assertIn(self.c.get(f'/api/profiles/{self.a.pk}/').status_code,(401,403))

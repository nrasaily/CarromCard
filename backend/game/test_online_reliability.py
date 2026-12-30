from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.db import OperationalError
from rest_framework.test import APIClient

from .models import Block, OnlineBoard, Room, Wallet
from .online_match import REPLAY_FRAME_LIMIT, TURN_SECONDS, initial

class OnlineReliabilityTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.a, self.b, self.outsider = [U.objects.create_user(username=n) for n in ('ra','rb','rc')]
        self.room = Room.objects.create(owner=self.a, capacity=2, name='Reliability')
        self.room.members.add(self.a,self.b)
        self.url = f'/api/rooms/{self.room.pk}/board/'
        self.client = APIClient()
        self.client.force_authenticate(self.a)
        self.assertEqual(self.client.post(self.url).status_code,200)

    def as_user(self,user):
        self.client.force_authenticate(user)

    def begin(self):
        for user in (self.a,self.b):
            self.as_user(user)
            self.assertEqual(self.client.post(self.url+'ready/').status_code,200)
        self.as_user(self.a)

    def state(self):
        return OnlineBoard.objects.get(room=self.room).state

    def save_state(self,**changes):
        s=self.state()
        s.update(changes)
        OnlineBoard.objects.filter(room=self.room).update(state=s)
        return s

    def test_ready_starts_clock_once(self):
        with patch('game.online_match.time.time',return_value=1000):
            first=self.client.post(self.url+'ready/').data
            self.assertIsNone(first['turn_deadline'])
            self.as_user(self.b)
            self.assertEqual(self.client.post(self.url+'ready/').data['turn_deadline'],1000+TURN_SECONDS)
        with patch('game.online_match.time.time',return_value=1001):
            self.assertEqual(self.client.post(self.url+'ready/').data['turn_deadline'],1000+TURN_SECONDS)

    def test_timeout_is_authoritative_and_no_wallet_or_hand_change(self):
        self.begin()
        s=self.save_state(turn_deadline=1000)
        with patch('game.online_match.time.time',return_value=999):
            self.assertEqual(self.client.post(self.url+'timeout/',{'revision':0}).status_code,409)
        with patch('game.online_match.time.time',return_value=1000):
            self.as_user(self.outsider)
            self.assertEqual(self.client.post(self.url+'timeout/',{'revision':0}).status_code,404)
            self.as_user(self.b)
            r=self.client.post(self.url+'timeout/',{'revision':0})
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.data['last_event'],{'kind':'timeout','player_id':self.a.pk})
            self.assertEqual(r.data['revision'],1)
            self.assertEqual(r.data['turn'],1)
            self.assertEqual(r.data['turn_deadline'],1000+TURN_SECONDS)
            self.assertEqual(self.client.post(self.url+'timeout/',{'revision':0}).status_code,409)
        self.assertEqual(self.state()['hands'],s['hands'])
        self.assertEqual(Wallet.objects.count(),0)

    def test_expired_shot_and_legacy_clock(self):
        self.begin()
        self.save_state(turn_deadline=1000)
        shot={'revision':0,'x':300,'angle':0,'power':5}
        with patch('game.online_match.time.time',return_value=1001):
            self.assertEqual(self.client.post(self.url+'shoot/',shot).status_code,409)
        s=self.state()
        del s['turn_deadline']
        OnlineBoard.objects.filter(room=self.room).update(state=s)
        self.assertEqual(self.client.post(self.url+'shoot/',shot).status_code,200)
        self.assertNotIn('turn_deadline',self.state())

    def test_idempotent_shot_and_authorized_replay(self):
        self.begin()
        shot={'revision':0,'x':300,'angle':0,'power':65,'request_id':str(uuid4())}
        r=self.client.post(self.url+'shoot/',shot)
        self.assertEqual(r.status_code,200)
        frames=r.data['replay']['frames']
        self.assertGreater(len(frames),1)
        self.assertLessEqual(len(frames),REPLAY_FRAME_LIMIT)
        self.assertIn(0,{c['n'] for c in frames[0]})
        for frame in frames:
            self.assertLessEqual(len(frame),20)
            self.assertTrue(all(set(c)=={'n','x','y'} for c in frame))
        self.assertEqual(self.client.post(self.url+'shoot/',shot).data['revision'],1)
        self.assertEqual(self.client.post(self.url+'shoot/',{**shot,'power':10}).status_code,409)
        self.as_user(self.b)
        b=self.client.get(self.url+'?after_revision=0')
        self.assertEqual(b.data['replay']['frames'],frames)
        self.assertNotIn('hands',b.data)
        self.assertNotIn('deck',b.data)
        self.assertNotIn('replay',self.client.get(self.url+'?after_revision=1').data)
        self.assertNotIn('replay',self.client.get(self.url).data)
        self.as_user(self.outsider)
        self.assertEqual(self.client.get(self.url+'?after_revision=0').status_code,404)
        self.assertEqual(self.state()['revision'],1)

    def test_rematch_preserves_old_board_requires_unanimous_consent(self):
        self.assertEqual(self.client.post(self.url+'rematch/',{'accept':True}).status_code,409)
        self.save_state(winner=self.a.pk)
        r=self.client.post(self.url+'rematch/',{'accept':True})
        self.assertEqual(r.data['rematch_votes'],[self.a.pk])
        self.assertIsNone(r.data['rematch_room_id'])
        self.assertEqual(self.client.post(self.url+'rematch/',{'accept':False}).data['rematch_votes'],[])
        self.client.post(self.url+'rematch/',{'accept':True})
        self.as_user(self.outsider)
        self.assertEqual(self.client.post(self.url+'rematch/',{'accept':True}).status_code,404)
        self.as_user(self.b)
        r=self.client.post(self.url+'rematch/',{'accept':True})
        new_id=r.data['rematch_room_id']
        self.assertIsNotNone(new_id)
        self.assertEqual(self.client.post(self.url+'rematch/',{'accept':True}).data['rematch_room_id'],new_id)
        self.assertEqual(Room.objects.count(),2)
        new_room=Room.objects.get(pk=new_id)
        self.assertIsNotNone(new_room.private_code)
        self.assertCountEqual(new_room.members.values_list('pk',flat=True),[self.a.pk,self.b.pk])
        fresh=OnlineBoard.objects.get(room=new_room).state
        self.assertEqual(fresh['ids'],[self.b.pk,self.a.pk])
        self.assertEqual(fresh['ready'],[])
        self.assertEqual(fresh['revision'],0)
        self.assertIsNone(fresh['winner'])
        self.assertEqual(self.state()['winner'],self.a.pk)
        self.assertEqual(Wallet.objects.count(),0)
        self.assertEqual(self.client.get(f'/api/rooms/{new_id}/board/').status_code,200)
        self.as_user(self.outsider)
        self.assertEqual(self.client.get(f'/api/rooms/{new_id}/board/').status_code,404)

    def test_blocked_roster_cannot_rematch_or_join_public_room(self):
        self.save_state(winner=self.a.pk)
        self.client.post(self.url+'rematch/',{'accept':True})
        Block.objects.create(owner=self.a,target=self.b)
        self.as_user(self.b)
        self.assertEqual(self.client.post(self.url+'rematch/',{'accept':True}).status_code,409)
        self.assertEqual(Room.objects.count(),1)
        public=Room.objects.create(owner=self.a,capacity=2,name='New')
        public.members.add(self.a)
        self.assertEqual(self.client.post(f'/api/rooms/{public.pk}/join/').status_code,404)

    def test_board_events_are_hints_only(self):
        # on_commit hooks must not deliver tokens, hands or other private state.
        with patch('game.views.notify') as notify:
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(self.url+'ready/')
        self.assertEqual(notify.call_count,2)
        for call in notify.call_args_list:
            self.assertEqual(call.args[1],{'event':'board_changed','room_id':self.room.pk,'revision':0})

    def test_database_error_and_cache_control(self):
        self.begin()
        with patch('game.online_match.locked_record',side_effect=OperationalError('temporary lock')):
            r=self.client.post(self.url+'shoot/',{'revision':0,'x':300,'angle':0,'power':5})
        self.assertEqual(r.status_code,503)
        self.assertEqual(self.state()['revision'],0)
        self.assertEqual(self.client.get(self.url)['Cache-Control'],'no-store')

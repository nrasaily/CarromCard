from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import OnlineBoard, Room


class MatchHistoryTests(TestCase):
    url = '/api/profiles/me/match-history/'

    def setUp(self):
        users = get_user_model()
        self.a = users.objects.create_user(username='history_a')
        self.b = users.objects.create_user(username='history_b')
        self.c = users.objects.create_user(username='history_c')
        self.client = APIClient()
        self.client.force_authenticate(self.a)

    def room(self, name, members, ids=None, winner=None, ready=None, initialized=True):
        room = Room.objects.create(owner=members[0], name=name, capacity=2,
                                   private_code='secret_' + str(Room.objects.count()))
        room.members.add(*members)
        if initialized:
            OnlineBoard.objects.create(room=room, state={
                'ids': ids if ids is not None else [u.pk for u in members],
                'winner': winner, 'ready': ready or [],
                'hands': {str(u.pk): [[1, 'H']] for u in members},
                'deck': [[2, 'S']], 'discard': [],
            })
        return room

    def test_auth_required(self):
        self.client.force_authenticate(None)
        self.assertIn(self.client.get(self.url).status_code, (401, 403))

    def test_empty_history(self):
        self.assertEqual(self.client.get(self.url).data, [])

    def test_history_outcomes_order_and_safe_fields(self):
        win = self.room('Won', [self.a, self.b], winner=self.a.pk)
        loss = self.room('Lost', [self.a, self.b], winner=self.b.pk)
        waiting = self.room('Waiting', [self.a, self.b], ready=[self.a.pk])
        active = self.room('Active', [self.a, self.b], ready=[self.a.pk, self.b.pk])
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        rows = response.data
        self.assertEqual([r['room_id'] for r in rows], [active.pk, waiting.pk, loss.pk, win.pk])
        self.assertEqual([r['outcome'] for r in rows], ['in_progress', 'waiting', 'lost', 'won'])
        self.assertEqual([r['can_resume'] for r in rows], [True, True, False, False])
        for row in rows:
            self.assertEqual(set(row), {'room_id', 'room_name', 'room_created_at',
                                        'player_count', 'outcome', 'can_resume'})
            self.assertEqual(row['player_count'], 2)

    def test_membership_and_participation_are_both_required(self):
        own = self.room('Mine', [self.a, self.b])
        self.room('Other players', [self.b, self.c])
        self.room('Not part of board', [self.a, self.b], ids=[self.b.pk, self.c.pk])
        self.room('No membership', [self.b, self.c], ids=[self.a.pk, self.b.pk])
        self.room('Lobby only', [self.a, self.b], initialized=False)
        self.assertEqual([r['room_id'] for r in self.client.get(self.url).data], [own.pk])

    def test_switch_accounts(self):
        a = self.room('A history', [self.a, self.c], winner=self.a.pk)
        b = self.room('B history', [self.b, self.c], winner=self.c.pk)
        self.assertEqual([r['room_id'] for r in self.client.get(self.url).data], [a.pk])
        self.client.force_authenticate(self.b)
        self.assertEqual([r['room_id'] for r in self.client.get(self.url).data], [b.pk])

    def test_bounded_latest_results_and_read_only(self):
        rooms = [self.room(f'Room {i}', [self.a, self.b]) for i in range(27)]
        result = self.client.get(self.url)
        self.assertEqual(len(result.data), 25)
        self.assertEqual([r['room_id'] for r in result.data], [r.pk for r in reversed(rooms[-25:])])
        self.assertEqual(self.client.post(self.url, {}, format='json').status_code, 405)
        self.assertEqual(OnlineBoard.objects.count(), 27)

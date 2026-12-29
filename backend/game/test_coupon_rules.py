from django.test import SimpleTestCase
from .online_match import initial, resolve

class CouponRulesTest(SimpleTestCase):
    def state(self, hands, turn=0):
        s=initial(list(range(1,len(hands)+1)))
        s.update(hands={str(i+1):h for i,h in enumerate(hands)}, turn=turn, deck=[], discard=[])
        return s
    def test_all_matching_cards(self):
        s=self.state([[(5,'H'),(5,'D'),(2,'S')],[(5,'C'),(3,'H')],[(5,'S'),(4,'H')]])
        resolve(s,[5]); self.assertEqual([len(h) for h in s['hands'].values()],[1,1,1]); self.assertEqual(len(s['discard']),4)
    def test_opponent_wins(self):
        s=self.state([[(2,'H')],[(5,'C')]])
        resolve(s,[5]); self.assertEqual(s['winner'],2); self.assertEqual(s['turn'],0)
    def test_active_wins_tie(self):
        s=self.state([[(5,'H')],[(5,'C')]],1)
        resolve(s,[5]); self.assertEqual(s['winner'],2)
    def test_active_wins_tie_even_if_not_empty(self):
        s=self.state([[(2,'H')],[(5,'C')],[(5,'S')]])
        resolve(s,[5]); self.assertEqual(s['winner'],1)
    def test_first_finish_stops_resolution(self):
        s=self.state([[(2,'H')],[(5,'C')]])
        resolve(s,[5,2,0]); self.assertEqual(s['winner'],2); self.assertEqual(s['hands']['1'],[(2,'H')]); rev=s['revision']; resolve(s,[2]); self.assertEqual(s['revision'],rev)
    def test_seven_players_unique_deal(self):
        s=initial(list(range(1,8))); cards=[tuple(c) for h in s['hands'].values() for c in h]; self.assertEqual(len(cards),49); self.assertEqual(len(set(cards)),49); self.assertEqual(len(s['deck']),3)
    def test_ace_through_king(self):
        for rank in range(1,14):
            s=self.state([[(rank,'H')],[(rank,'S')]])
            resolve(s,[rank]); self.assertEqual(s['winner'],1)

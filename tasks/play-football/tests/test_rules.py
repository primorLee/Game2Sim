import unittest
import importlib.util
from env.rules import crossing


class Rules(unittest.TestCase):
    def test_whole_ball(self):
        self.assertIsNone(crossing((4.4,0,.11),(4.59,0,.11),0))
        self.assertEqual(crossing((4.59,0,.11),(4.62,0,.11),0),('goal',0))

    def test_own_goal(self):
        self.assertEqual(crossing((-4,0,.11),(-5,0,.11),0),('goal',1))

    def test_above_bar(self):
        self.assertEqual(crossing((4,0,1.3),(5,0,1.3),0),('goal_kick',1))

    def test_corner(self):
        self.assertEqual(crossing((4,2,.11),(5,2,.11),1),('corner',0))

    def test_touchline(self):
        self.assertEqual(crossing((0,3,.11),(0,3.2,.11),1),('kick_in',0))

    def test_first_line(self):
        self.assertEqual(crossing((4,3,.11),(5,4,.11),0),('kick_in',1))


@unittest.skipUnless(importlib.util.find_spec('mujoco'),'MuJoCo required')
class Match(unittest.TestCase):
    def test_repeat(self):
        from env.match import play
        result=play(('combine','combine'),3)
        self.assertEqual(result,play(('combine','combine'),3))
        score,events,_=result
        for team in range(2):
            self.assertEqual(score[team],sum(e['team']==team and e['event']=='goal' for e in events))
            self.assertTrue(any(e['team']==team and e['event']=='pass' for e in events))

    def test_g1(self):
        from env.render import arena
        self.assertEqual(arena().nq,116)

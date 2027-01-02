import unittest
from env.rules import Game,DEADLINE,OFFER_DEADLINE,GOALS
def accepted_examined(rules_off=()):
 g=Game(rules_off);g.accept();g.examine(12,True);return g
class Rules(unittest.TestCase):
 def test_threshold(self):
  g=accepted_examined();g.submit(48,True);self.assertFalse(g.completed)
  g.submit(92,True);self.assertTrue(g.completed)
 def test_off_one_rule(self):
  g=accepted_examined(("job_minimum",));g.submit(48,False);self.assertFalse(g.completed)
  g.submit(48,True);self.assertTrue(g.completed)
 def test_requires_two_latches(self):
  g=accepted_examined();g.latch("left",True);g.submit(92,True);self.assertFalse(g.completed)
  g.latch("right",True);self.assertFalse(g.latch("left",False))
  g.latch("left",True);g.latch("right",True);g.submit(92,True);self.assertTrue(g.completed)
 def test_repeated_event_not_double_scored(self):
  g=Game();g.emit("old_removed");score=g.score;g.emit("old_removed");self.assertEqual(g.score,score)
 def test_timeout(self):
  g=accepted_examined();g.tick(DEADLINE);self.assertTrue(g.timed_out)
 def test_offer_expires_and_no_credit(self):
  g=Game();g.tick(OFFER_DEADLINE);self.assertTrue(g.timed_out);self.assertEqual(g.credits,100);self.assertEqual(g.score,0.)
 def test_accept_and_real_inspection_required(self):
  g=Game();g.submit(92,True);self.assertFalse(g.completed)
  g.accept();g.examine(12,False);g.submit(92,True);self.assertFalse(g.completed)
  g.examine(12,True);g.submit(92,True);self.assertTrue(g.completed)
  self.assertEqual(g.credits,220);g.submit(92,True);self.assertEqual(g.credits,220)
 def test_assembly_guard_off_isolated(self):
  g=accepted_examined(("job_assembly",));g.submit(48,False);self.assertFalse(g.completed)
  g=accepted_examined(("job_assembly",));g.submit(None,False);self.assertFalse(g.completed)
  g=accepted_examined(("job_assembly",));g.submit(92,False);self.assertTrue(g.completed)
 def test_full_sequence_unique_goals_are_thirteen(self):
  g=Game()
  for k in GOALS:g.emit(k)
  self.assertEqual(len(GOALS),13)
  self.assertEqual(g.score,100.)
  g.emit("hood_opened");self.assertEqual(g.score,100.)

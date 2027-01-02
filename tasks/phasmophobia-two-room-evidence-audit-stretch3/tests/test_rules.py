import unittest
from env.rules import Investigation,KINDS,TIME_LIMIT
class RuleTests(unittest.TestCase):
 def prepare(self,g,room):
  for r in ("A","B"):g.sample(r)
  for i in range(3):g.place(i,room)
 def test_unpressed_submission_rejected(self):
  g=Investigation(0);self.prepare(g,g.active);g.collect(4.,0.);self.assertEqual(len(g.evidence),3);g.submit(g.ghost);self.assertFalse(g.complete)
 def test_confirmed_correct_choice(self):
  g=Investigation(0);self.prepare(g,g.active);g.collect(4.,0.);g.mark_journal(g.ghost);g.submit(g.ghost);self.assertTrue(g.complete)
 def test_only_local_evidence_off_recovers_wrong_room(self):
  for seed in range(16):
   a=Investigation(seed);b=Investigation(seed,("local_evidence",));r="B" if a.active=="A" else "A"
   for g in (a,b):self.prepare(g,r);g.collect(4.,0.);g.mark_journal(g.ghost);g.submit(g.ghost)
   self.assertFalse(a.complete);self.assertTrue(b.complete)
 def test_time_scale(self):
  g=Investigation(0,(),1.6);self.prepare(g,g.active);g.collect(.8,0.);self.assertEqual(len(g.evidence),0);g.collect(2.8,0.);self.assertEqual(len(g.evidence),3)
  g.tick(TIME_LIMIT*1.6-.004);self.assertFalse(g.over);g.tick(TIME_LIMIT*1.6);self.assertTrue(g.timed_out)
 def test_journal_rule_bypass_distinct(self):
  g=Investigation(0,("journal_press","require_evidence"));g.submit(g.ghost);self.assertTrue(g.complete);self.assertIn("unpressed_credit",[e["event"] for e in g.events])

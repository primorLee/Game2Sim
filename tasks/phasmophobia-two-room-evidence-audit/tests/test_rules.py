import unittest
from env.rules import Investigation,SIGNATURE
class RuleTests(unittest.TestCase):
 def test_distinct_signatures(self):self.assertEqual(len(set(SIGNATURE.values())),3)
 def prepare(self,g,room):
  g.sample("A");g.sample("B")
  for i in range(3):g.place(i,room)
 def test_wrong_location_off(self):
  g=Investigation(0);other={"A":"B","B":"A"}[g.active];self.prepare(g,other);g.collect(4,0);self.assertFalse(g.evidence);g.submit(g.ghost);self.assertFalse(g.complete)
  h=Investigation(0,("local_evidence",));self.prepare(h,other);h.collect(4,0);h.mark_journal(h.ghost);h.submit(h.ghost);self.assertTrue(h.complete)
 def test_retreat_and_wrong_guess(self):
  g=Investigation(2);self.prepare(g,g.active);g.collect(4,.79);self.assertFalse(g.evidence)
  g.collect(4,0);self.assertTrue(g.evidence["book"]);g.submit(next(x for x in SIGNATURE if x!=g.ghost));self.assertFalse(g.complete)
 def test_guess_without_evidence(self):
  g=Investigation(4);g.submit(g.ghost);self.assertFalse(g.complete)
  h=Investigation(4,("require_evidence","journal_press"));h.submit(h.ghost);self.assertTrue(h.complete);self.assertEqual(h.events[0]["event"],"uncorroborated_credit")
 def test_submit_without_press(self):
  g=Investigation(3);self.prepare(g,g.active);g.collect(4,0);self.assertEqual(len(g.evidence),3);g.submit(g.ghost);self.assertFalse(g.complete)
  h=Investigation(3,("journal_press",));self.prepare(h,h.active);h.collect(4,0);h.submit(h.ghost);self.assertTrue(h.complete);self.assertIn("unpressed_credit",[e["event"] for e in h.events])
 def test_survey_independent_of_ablated_gate(self):
  for seed in range(16):
   a,b=Investigation(seed),Investigation(seed,("local_evidence",))
   for room in ("A","B"):a.sample(room);b.sample(room)
   self.assertEqual(a.survey,b.survey);self.assertEqual(min(a.survey,key=a.survey.get),a.active)
 def test_timeout(self):
  g=Investigation(1);g.tick(165.);self.assertTrue(g.timed_out)

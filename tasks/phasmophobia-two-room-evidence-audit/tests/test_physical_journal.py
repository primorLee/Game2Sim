import unittest,importlib.util
@unittest.skipUnless(importlib.util.find_spec("mujoco"),"physics dependency not installed")
class PhysicalJournal(unittest.TestCase):
 def test_no_contact_no_selection(self):
  from env.physics import FieldRobot
  m=FieldRobot(0)
  try:
   m.arm_to(.30,0,1.02,'press')
   self.assertFalse(m.rule.journal_selected)
   self.assertEqual(m.journal_metrics['hand_contacts'],0)
  finally:m.close()
 def test_real_button_contact(self):
  from env.physics import FieldRobot
  from policies.plans import journal_press
  from env.rules import KINDS
  m=FieldRobot(1)
  try:
   journal_press(m,KINDS[1])
   self.assertEqual(m.rule.journal_selected,KINDS[1])
   q=m.journal_metrics['max_travel_m']
   self.assertLessEqual(max(q),.019)
   self.assertGreaterEqual(q[1],.007)
   self.assertEqual(q[0],0.)
   self.assertEqual(q[2],0.)
   self.assertGreater(m.journal_metrics["hand_contacts"],0)
   self.assertLess(m.journal_metrics["hand_peak_normal_N"],10.)
   self.assertLess(m.journal_metrics["other_peak_normal_N"],10.)
  finally:m.close()

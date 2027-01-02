import importlib.util
import unittest
@unittest.skipUnless(importlib.util.find_spec("mujoco"),"native MuJoCo not installed")
class NativeTests(unittest.TestCase):
 def test_reset_and_no_command_only_selection(self):
  from env.physics import FieldRobot
  from env.journal import journal_tick
  m=FieldRobot(0)
  try:
   self.assertEqual(len(m.journal_qids),3);self.assertEqual(m.rule.journal_selected,"")
   m.action="press"
   for _ in range(10):journal_tick(m)
   self.assertEqual(m.rule.journal_selected,"")
   self.assertTrue(all(abs(m.data.qpos[q])<1e-4 for q in m.journal_qids))
  finally:m.close()
 def test_detector_schedule_equals_physical_elapsed(self):
  from env.physics import FieldRobot,DT
  from unittest.mock import patch
  m=FieldRobot(0)
  try:
   with patch.object(m,'monitor',wraps=m.monitor) as mon:
    before=m.rule.seconds;m.wait(.064)
    self.assertEqual(mon.call_count,8);self.assertAlmostEqual(m.rule.seconds-before,8*DT)
   self.assertEqual(m.qpos_indices[:2],[24,25])
  finally:m.close()

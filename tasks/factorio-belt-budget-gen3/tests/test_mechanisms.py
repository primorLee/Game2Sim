import importlib.util
import unittest

# The repository static check intentionally runs without simulator dependencies.
# Keep these real contact tests discoverable there, and run all of them when
# the task’s declared native dependencies have been installed for replay.
HAS_SIMULATOR = all(importlib.util.find_spec(name) is not None for name in ("pybullet", "PIL", "numpy"))
if HAS_SIMULATOR:
 from env.factory import Factory
 from policies.plans import open_furnace,pull_output_drawer,configure

@unittest.skipUnless(HAS_SIMULATOR,"install the declared simulator dependencies for physical tests")
class PhysicalInterfaces(unittest.TestCase):
 def test_actual_open_pull_press(self):
  w=Factory(41)
  try:
   self.assertFalse(w.hatch_open);self.assertFalse(w.tray_pulled)
   open_furnace(w);pull_output_drawer(w);configure(w)
   events={e['event']:e for e in w.game.events}
   self.assertGreaterEqual(events['furnace_access_opened']['travel_m'],.112)
   self.assertTrue(events['furnace_access_opened']['physical_contact'])
   self.assertGreaterEqual(events['output_drawer_pulled']['travel_m'],.105)
   self.assertTrue(events['output_drawer_pulled']['physical_bilateral_contact'])
   self.assertGreaterEqual(events['selector_pressed']['deflection_m'],.009)
   self.assertGreaterEqual(events['selector_pressed']['contact_s'],.06)
  finally:w.close()

 def test_risk_layout_initial_closure_and_no_false_events(self):
  # These five seeds had near-edge tray/pad overlaps in the superseded
  # 84mm prototype; the final 76mm shape has 160-seed positive clearance.
  for seed in (25,81,118,119,123):
   with self.subTest(seed=seed):
    w=Factory(seed)
    try:
     for b in (w.hatch,w.drawer):self.assertLess(abs(w.call("getJointState",b,0)[0]),.003)
     w.wait(.25)
     self.assertFalse(w.hatch_open);self.assertFalse(w.tray_pulled)
     self.assertFalse(any(e["event"] in ("furnace_access_opened","output_drawer_pulled") for e in w.game.events))
     self.assertEqual(w.game.score,0)
    finally:w.close()
 def test_worst_margin_seed_actual_interfaces(self):
  w=Factory(123)
  try:
   open_furnace(w);pull_output_drawer(w);configure(w)
   self.assertTrue(w.hatch_open);self.assertTrue(w.tray_pulled);self.assertTrue(w.game.belt_configured)
   self.assertGreaterEqual(w.call("getJointState",w.hatch,0)[0],.112)
   self.assertGreaterEqual(w.call("getJointState",w.drawer,0)[0],.105)
  finally:w.close()

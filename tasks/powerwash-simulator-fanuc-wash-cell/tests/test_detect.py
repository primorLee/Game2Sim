import unittest,importlib.util,pathlib
HAS_SIM=importlib.util.find_spec('mujoco') is not None and (pathlib.Path(__file__).parents[1]/'downloads/menagerie/fanuc_crx5ia/crx5ia.xml').exists()
@unittest.skipUnless(HAS_SIM,'simulator or downloaded model unavailable')
class Detectors(unittest.TestCase):
    def test_ungripped_no_credit(self):
        import numpy as np
        from env.workcell import build,settle
        from env.detect import grip_contact,spray
        m,d=build(0);settle(m,d,1.);c=np.zeros(m.ngeom)
        self.assertFalse(grip_contact(m,d));spray(m,d,c,True,[],enabled=True)
        self.assertEqual(c.sum(),0)

    def test_unpressed_without_robot_contact(self):
        import mujoco as mj
        from env.workcell import build,settle,switch_pressed
        m,d=build(0);settle(m,d,1.)
        self.assertFalse(switch_pressed(m,d))
        # A depressed cap by itself is not sufficient.
        d.joint('washer_switch_travel').qpos[0]=.012
        mj.mj_forward(m,d)
        self.assertFalse(switch_pressed(m,d))

    def test_disabled_washer_cannot_credit_even_with_grip(self):
        import numpy as np
        from unittest.mock import patch
        from env.workcell import build
        from env.detect import spray
        m,d=build(0);c=np.zeros(m.ngeom);events=[]
        with patch('env.detect.grip_contact',return_value=True):
            spray(m,d,c,True,events,enabled=False)
        self.assertEqual(c.sum(),0)
        self.assertEqual(events,[])

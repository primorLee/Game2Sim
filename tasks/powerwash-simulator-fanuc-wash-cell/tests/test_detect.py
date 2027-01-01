import unittest,importlib.util,pathlib
HAS_SIM=importlib.util.find_spec('mujoco') is not None and (pathlib.Path(__file__).parents[1]/'downloads/menagerie/fanuc_crx5ia/crx5ia.xml').exists()
@unittest.skipUnless(HAS_SIM,'simulator or downloaded model unavailable')
class Detectors(unittest.TestCase):
    def test_ungripped_no_credit(self):
        import numpy as np
        from env.workcell import build,settle
        from env.detect import grip_contact,spray
        m,d=build(0);settle(m,d,1.);c=np.zeros(m.ngeom)
        self.assertFalse(grip_contact(m,d));spray(m,d,c,True,[])
        self.assertEqual(c.sum(),0)

import unittest,importlib.util,pathlib
HAS_SIM=importlib.util.find_spec('mujoco') is not None and (pathlib.Path(__file__).parents[1]/'downloads/menagerie/fanuc_crx5ia/crx5ia.xml').exists()
@unittest.skipUnless(HAS_SIM,'simulator or downloaded model unavailable')
class Reset(unittest.TestCase):
    def test_seed_reproducibility(self):
        from env.trial import describe
        self.assertEqual(describe(2),describe(2))
        self.assertNotEqual(describe(2)['layout'],describe(3)['layout'])
    def test_layout_160(self):
        from env.trial import describe
        self.assertFalse(any(describe(s)['problems'] for s in range(160)))

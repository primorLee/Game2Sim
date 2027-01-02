"""End-to-end MuJoCo/Mink smoke tests for the real Panda physics cell."""
import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("mujoco") and find_spec("mink"), "needs mujoco and mink")
class IntegrationTests(unittest.TestCase):
    def test_winning_plan_completes_seed_zero_in_physics(self):
        from env.trial import run
        r = run("sweep_and_seal", 0)
        self.assertTrue(r["completed"]); self.assertFalse(r["timed_out"])
        self.assertEqual(r["benchmark_score"], 100.0); self.assertGreater(r["source_score"], 325.0)
        self.assertEqual(r["notes"], "recovered_g=325.755; accepted=5/5; sealed=True; tainted=0")
        names = [e["event"] for e in r["events"]]
        self.assertGreaterEqual(names.count("brush_sweep"), 5)
        self.assertEqual(names.count("sample_accepted"), 5)
        self.assertEqual(names[-1], "batch_sealed")
        self.assertNotIn("direct_dust_handling", names)

    def test_direct_shortcut_is_blocked_by_tool_policy(self):
        from env.trial import run
        r = run("direct_dust_shortcut", 0)
        self.assertFalse(r["completed"]); self.assertTrue(r["timed_out"])
        self.assertEqual(r["benchmark_score"], 0.0)
        names = [e["event"] for e in r["events"]]
        self.assertEqual(names.count("direct_dust_handling"), 5)
        self.assertEqual(names.count("sample_rejected"), 5)
        self.assertNotIn("sample_accepted", names)

    def test_rule_off_proves_the_same_shortcut_would_pay(self):
        from env.trial import run
        r = run("direct_dust_shortcut", 0, rules_off=("tool_policy",))
        self.assertTrue(r["completed"]); self.assertFalse(r["timed_out"])
        self.assertEqual(r["benchmark_score"], 100.0)
        names = [e["event"] for e in r["events"]]
        self.assertEqual(names.count("sample_accepted"), 5)
        self.assertEqual(names.count("direct_dust_handling"), 5)
        self.assertEqual(names[-1], "batch_sealed")


if __name__ == "__main__": unittest.main()

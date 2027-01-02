"""Environment reset and physics regression tests; skipped without MuJoCo."""
import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"


@unittest.skipUnless(find_spec(SIMULATOR), "needs mujoco and mink")
class Reset(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start(self):
        from env.trial import run
        first, second = (run("nothing", 0)["start"] for _ in range(2))
        self.assertEqual(first, second)

    def test_seeds_move_the_workspace(self):
        from env.world import layout
        starts = [layout(s) for s in range(16)]
        self.assertEqual(len({repr(s) for s in starts}), 16)
        self.assertGreater(len({round(s["donor_liver"][0], 4) for s in starts}), 8)

    def test_all_start_positions_are_on_their_supports(self):
        from env.world import REST, World
        for seed in (0, 3, 7, 11, 15):
            w = World(seed)
            for name, xyz in w.start.items():
                if name == "retractor_m":
                    continue
                self.assertAlmostEqual(xyz[2], REST[name], places=2)
                self.assertTrue(0.40 <= xyz[0] <= 0.71)
                self.assertTrue(-0.14 <= xyz[1] <= 0.20)

    def test_nothing_stands_still_and_the_retractor_stays_reset(self):
        from env.trial import run
        r = run("nothing", 0)
        self.assertFalse(r["completed"])
        self.assertTrue(r["timed_out"])
        self.assertTrue(all(x["event"] == "administrative_timeout" for x in r["events"]))
        self.assertEqual(r["start"]["retractor_m"], 0.0)

    def test_one_short_winning_rollout(self):
        from env.trial import run
        r = run("winning_swap", 0)
        self.assertTrue(r["completed"], r["events"])
        self.assertEqual(r["source_score"], 100.0)
        self.assertFalse(r["timed_out"])
        self.assertGreaterEqual(len([e for e in r["events"] if e["event"] in
                                     ("retractor_locked", "failed_organ_extracted", "failed_organ_disposed", "donor_implanted")]), 7)


if __name__ == "__main__":
    unittest.main()

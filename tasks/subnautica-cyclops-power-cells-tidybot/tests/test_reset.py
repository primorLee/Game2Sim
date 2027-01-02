"""Simulator reset determinism, 60 s idle stability, hazard, and shortcut ablation tests."""

from __future__ import annotations

import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class TestReset(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start(self):
        from env.trial import run

        first = run("nothing", 100)
        second = run("nothing", 100)
        self.assertEqual(first["start"], second["start"])
        self.assertFalse(first["completed"])
        self.assertTrue(first["timed_out"])
        self.assertEqual(first["source_score"], 0.0)
        self.assertEqual(first["events"][-1]["event"], "hull_flood_critical")

    def test_different_seeds_give_different_starts(self):
        from env.trial import run

        a = run("nothing", 100)
        b = run("nothing", 101)
        self.assertNotEqual(a["start"], b["start"])

    def test_idle_scene_is_physically_stable_for_full_minute(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import CyclopsEngineEnv

        layout = make_layout(100)
        game = Game(off=("hull_breach_flooding",))
        env = CyclopsEngineEnv(layout, game)
        try:
            init_items = {name: env.item_pos(name).copy() for name in env.item_info}
            init_brk = env.breaker_angle()
            env.wait_seconds(60.0)
            for name, p0 in init_items.items():
                p1 = env.item_pos(name)
                drift = float(((p1 - p0) ** 2).sum() ** 0.5)
                self.assertLess(drift, 0.005, f"{name} drifted {drift:.4f} m while idle")
            self.assertLess(abs(env.breaker_angle() - init_brk), 0.01)
            self.assertEqual(game.score, 0.0)
            self.assertEqual(game.trace, [])
        finally:
            env.close()

    def test_shortcut_trips_breaker_on_and_beats_win_when_interlock_off(self):
        from env.trial import run

        win_res = run("win", 100)
        short_on = run("shortcut", 100)
        short_off = run("shortcut", 100, ("breaker_interlock_enforcement",))
        self.assertTrue(win_res["completed"])
        self.assertEqual(win_res["source_score"], 8.0)
        self.assertFalse(short_on["completed"])
        self.assertTrue(any(e["event"] == "premature_breaker_flip" for e in short_on["events"]))
        self.assertLess(short_on["source_score"], win_res["source_score"])
        self.assertTrue(short_off["completed"])
        self.assertEqual(short_off["benchmark_score"], win_res["benchmark_score"])
        self.assertLess(short_off["seconds"], win_res["seconds"])

    def test_lose_floods_on_and_succeeds_when_hull_breach_flooding_off(self):
        from env.trial import run

        lose_on = run("lose", 100)
        lose_off = run("lose", 100, ("hull_breach_flooding",))
        self.assertFalse(lose_on["completed"])
        self.assertTrue(lose_on["timed_out"])
        self.assertEqual(lose_on["events"][-1]["event"], "hull_flood_critical")
        self.assertTrue(lose_off["completed"])
        self.assertEqual(lose_off["source_score"], 8.0)

    def test_sweeping_electrical_arc_disables_reckless_rover(self):
        from env.trial import run

        res = run("arc_reckless", 100)
        self.assertFalse(res["completed"])
        self.assertFalse(res["timed_out"])
        self.assertEqual(res["events"][-1]["event"], "arc_hazard_hit")

    def test_unseen_seed_wins_deterministically(self):
        from env.trial import run

        r1 = run("win", 200)
        r2 = run("win", 200)
        self.assertTrue(r1["completed"])
        self.assertEqual(r1["source_score"], 8.0)
        self.assertEqual(r1["seconds"], r2["seconds"])
        self.assertEqual(r1["events"], r2["events"])


if __name__ == "__main__":
    unittest.main()

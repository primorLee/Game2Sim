"""Simulator reset determinism, 60 s idle stability, and shortcut rule-off verification tests."""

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
        self.assertEqual(first["events"][-1]["event"], "match_time_expired")

    def test_different_seeds_give_different_starts(self):
        from env.trial import run

        a = run("nothing", 100)
        b = run("nothing", 101)
        self.assertNotEqual(a["start"], b["start"])

    def test_idle_scene_is_physically_stable_for_full_minute(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import LollipopFactoryEnv

        layout = make_layout(100)
        game = Game()
        env = LollipopFactoryEnv(layout, game)
        try:
            init_candies = {name: env.candy_pos(name).copy() for name in env.candy_info}
            init_lever = env.lever_angle()
            init_leaves = (
                float(env.data.qpos[env.trapdoor_l_qadr]),
                float(env.data.qpos[env.trapdoor_r_qadr]),
            )
            env.wait_seconds(60.0)
            for name, p0 in init_candies.items():
                p1 = env.candy_pos(name)
                drift = float(((p1 - p0) ** 2).sum() ** 0.5)
                self.assertLess(drift, 0.005, f"{name} drifted {drift:.4f} m while idle")
            self.assertLess(abs(env.lever_angle() - init_lever), 0.01)
            self.assertLess(abs(float(env.data.qpos[env.trapdoor_l_qadr]) - init_leaves[0]), 0.01)
            self.assertLess(abs(float(env.data.qpos[env.trapdoor_r_qadr]) - init_leaves[1]), 0.01)
            self.assertEqual(game.score, 0.0)
            self.assertEqual(game.trace, [])
        finally:
            env.close()

    def test_shortcut_beats_win_when_trapdoor_lever_enforcement_is_off(self):
        from env.trial import run

        win_res = run("win", 100)
        short_on = run("shortcut", 100)
        short_off = run("shortcut", 100, ("trapdoor_lever_enforcement",))
        self.assertTrue(win_res["completed"])
        self.assertFalse(short_on["completed"])
        self.assertTrue(any(e["event"] == "closed_trapdoor_dump" for e in short_on["events"]))
        self.assertTrue(short_off["completed"])
        self.assertEqual(short_off["source_score"], win_res["source_score"])
        self.assertLess(short_off["seconds"], win_res["seconds"])


if __name__ == "__main__":
    unittest.main()

"""Simulator reset determinism, idle stability, and shortcut rule-off proof tests."""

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
        self.assertEqual(first["events"][-1]["event"], "first_nightfall")

    def test_different_seeds_give_different_starts(self):
        from env.trial import run

        a = run("nothing", 100)
        b = run("nothing", 101)
        self.assertNotEqual(a["start"], b["start"])

    def test_idle_scene_is_physically_stable_for_full_minute(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import ShelterEnv

        layout = make_layout(100)
        game = Game()
        env = ShelterEnv(layout, game)
        try:
            init_logs = {lg["name"]: env.item_pos(lg["name"]).copy() for lg in layout["logs"]}
            init_lever = env.craft_lever_angle()
            init_door = env.door_hinge_angle()
            env.wait_seconds(60.0)
            for name, p0 in init_logs.items():
                p1 = env.item_pos(name)
                drift = float(((p1 - p0) ** 2).sum() ** 0.5)
                self.assertLess(drift, 0.005, f"{name} drifted {drift:.4f} m while idle")
            self.assertLess(abs(env.craft_lever_angle() - init_lever), 0.01)
            self.assertLess(abs(env.door_hinge_angle() - init_door), 0.01)
            self.assertEqual(game.score, 0.0)
            self.assertEqual(game.trace, [])
        finally:
            env.close()

    def test_shortcut_succeeds_faster_when_door_craft_enforcement_is_off(self):
        from env.trial import run

        res_off = run("shortcut", 100, rules_off=("door_craft_enforcement",))
        self.assertTrue(res_off["completed"])
        self.assertFalse(res_off["timed_out"])
        self.assertEqual(res_off["source_score"], 1000.0)
        self.assertLess(res_off["seconds"], 100.0)


if __name__ == "__main__":
    unittest.main()

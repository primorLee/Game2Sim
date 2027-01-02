"""Simulator reset determinism & idle stability tests (skipped on Python-only CI)."""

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
        self.assertEqual(first["events"][-1]["event"], "blood_moon_deadline")

    def test_different_seeds_give_different_starts(self):
        from env.trial import run

        a = run("nothing", 100)
        b = run("nothing", 101)
        self.assertNotEqual(a["start"], b["start"])

    def test_idle_scene_is_physically_stable_for_full_minute(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import HordeWallEnv

        layout = make_layout(100)
        game = Game()
        env = HordeWallEnv(layout, game)
        try:
            init_panels = {name: env.panel_pos(name).copy() for name in env.panel_info}
            init_latches = {b["name"]: float(env.data.qpos[env.bay_info[b["name"]]["latch_qadr"]]) for b in layout["bays"]}
            # Wait 60 simulated seconds with zero commands
            env.wait_seconds(60.0)
            for name, p0 in init_panels.items():
                p1 = env.panel_pos(name)
                drift = float(((p1 - p0) ** 2).sum() ** 0.5)
                self.assertLess(drift, 0.005, f"{name} drifted {drift:.4f} m while idle")
            for bname, a0 in init_latches.items():
                a1 = float(env.data.qpos[env.bay_info[bname]["latch_qadr"]])
                self.assertLess(abs(a1 - a0), 0.01, f"{bname} latch drifted {a1 - a0:.4f} rad while idle")
            self.assertEqual(game.score, 0.0)
            self.assertEqual(game.trace, [])
        finally:
            env.close()


if __name__ == "__main__":
    unittest.main()

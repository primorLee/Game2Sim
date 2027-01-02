"""MuJoCo 4.2.0 rigid-body physics & reset tests for Half-Life 2: Route Kanal.

Skipped cleanly under pure-stdlib `python -S` when MuJoCo is unavailable.
"""

from __future__ import annotations

import math
import unittest

try:
    import mujoco  # noqa: F401
    _HAS_MUJOCO = True
except Exception:
    _HAS_MUJOCO = False


@unittest.skipUnless(_HAS_MUJOCO, "MuJoCo not installed in pure-stdlib environment")
class TestPhysicsAndReset(unittest.TestCase):
    def test_idle_stability_60s(self) -> None:
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import RouteKanalEnv

        env = RouteKanalEnv(make_layout(0), Game())
        env.reset()
        init_pos = {k: env.object_pos(k).copy() for k in env.obj_info}
        env.wait_seconds(60.0, label="idle_60s")

        self.assertFalse(env.game.over)
        self.assertEqual(env.game.source_score, 0.0)
        self.assertEqual(env.game.prohibited_events, [])
        self.assertLess(env.seesaw_angle_rad(), -0.30)
        self.assertFalse(env.game.seesaw_tipped)
        for k, p0 in init_pos.items():
            p1 = env.object_pos(k)
            drift = float(math.sqrt(sum((float(a - b) ** 2) for a, b in zip(p0, p1))))
            self.assertLess(drift, 0.015, f"{k} drifted {drift:.4f} m over 60 s idle")

    def test_seesaw_pure_gravity_1_2_3_blocks_and_removal(self) -> None:
        import mujoco
        from env.layout import SEESAW_UP_ANGLE, make_layout
        from env.rules import Game
        from env.sim import RouteKanalEnv

        env = RouteKanalEnv(make_layout(0), Game())
        m, d = env.model, env.data

        # 0, 1, and 2 cinderblocks must NOT tip the beam (pure gravity counterweight holds UP)
        for nblocks in (0, 1, 2):
            env.reset()
            for i in range(nblocks):
                bname = f"block_{i + 1}"
                bp = d.site_xpos[env.bay_sids[i]].copy()
                ba = env.obj_info[bname]["qadr"]
                d.qpos[ba : ba + 3] = [bp[0], bp[1], bp[2] + 0.012]
                d.qpos[ba + 3 : ba + 7] = [math.cos(0.5 * SEESAW_UP_ANGLE), 0.0, math.sin(0.5 * SEESAW_UP_ANGLE), 0.0]
            mujoco.mj_forward(m, d)
            env.wait_seconds(2.5, label=f"check_{nblocks}_blocks")
            self.assertLess(env.seesaw_angle_rad(), -0.28, f"{nblocks} blocks should stay UP")
            self.assertFalse(env.game.seesaw_tipped)

        # All 3 cinderblocks tip beam smoothly DOWN to level 0.00 rad
        env.reset()
        for i in range(3):
            bname = f"block_{i + 1}"
            bp = d.site_xpos[env.bay_sids[i]].copy()
            ba = env.obj_info[bname]["qadr"]
            d.qpos[ba : ba + 3] = [bp[0], bp[1], bp[2] + 0.012]
            d.qpos[ba + 3 : ba + 7] = [math.cos(0.5 * SEESAW_UP_ANGLE), 0.0, math.sin(0.5 * SEESAW_UP_ANGLE), 0.0]
        mujoco.mj_forward(m, d)
        env.wait_seconds(3.0, label="check_3_blocks")
        self.assertGreater(env.seesaw_angle_rad(), -0.05)
        self.assertTrue(env.game.seesaw_tipped)

        # Removing both Combine batteries leaves the 3-block seesaw firmly DOWN
        for bname, y_off in (("battery_1", 0.0), ("battery_2", 0.25)):
            ba = env.obj_info[bname]["qadr"]
            d.qpos[ba : ba + 3] = [-4.1, y_off, 0.02]
            d.qpos[ba + 3 : ba + 7] = [1.0, 0.0, 0.0, 0.0]
        mujoco.mj_forward(m, d)
        env.wait_seconds(2.0, label="check_0_bats")
        self.assertGreater(env.seesaw_angle_rad(), -0.05)
        self.assertTrue(env.game.seesaw_tipped)

        # Removing 1 cinderblock swings the beam right back UP!
        ba = env.obj_info["block_3"]["qadr"]
        d.qpos[ba : ba + 3] = [-4.1, -1.0, 0.02]
        d.qpos[ba + 3 : ba + 7] = [1.0, 0.0, 0.0, 0.0]
        mujoco.mj_forward(m, d)
        env.wait_seconds(3.0, label="check_remove_1_block")
        self.assertLess(env.seesaw_angle_rad(), -0.28)
        self.assertFalse(env.game.seesaw_tipped)

    def test_battery_upright_sockets_retract_combine_barrier(self) -> None:
        import mujoco
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import RouteKanalEnv

        env = RouteKanalEnv(make_layout(0), Game())
        env.reset()
        m, d = env.model, env.data
        env.game.happen("seesaw_tipped", blocks=3, angle_deg=0.0)

        # Seat battery_1 upright in socket_1 -> barrier stays closed
        s1 = d.site_xpos[env.socket_floor_sids["socket_1"]].copy()
        ba1 = env.obj_info["battery_1"]["qadr"]
        d.qpos[ba1 : ba1 + 3] = [s1[0], s1[1], s1[2] + 0.004]
        d.qpos[ba1 + 3 : ba1 + 7] = [1.0, 0.0, 0.0, 0.0]
        mujoco.mj_forward(m, d)
        env.wait_seconds(0.8, label="one_bat")
        self.assertEqual(env.game.socket_1_battery, "battery_1")
        self.assertFalse(env.game.forcefield_deactivated)
        self.assertLess(min(env.barrier_slides_m()), 0.10)

        # Seat battery_2 upright in socket_2 -> barrier slides open > 0.72 m
        s2 = d.site_xpos[env.socket_floor_sids["socket_2"]].copy()
        ba2 = env.obj_info["battery_2"]["qadr"]
        d.qpos[ba2 : ba2 + 3] = [s2[0], s2[1], s2[2] + 0.004]
        d.qpos[ba2 + 3 : ba2 + 7] = [1.0, 0.0, 0.0, 0.0]
        mujoco.mj_forward(m, d)
        env.wait_seconds(1.2, label="two_bats")
        self.assertEqual(env.game.socket_2_battery, "battery_2")
        self.assertTrue(env.game.forcefield_deactivated)
        self.assertGreater(min(env.barrier_slides_m()), 0.72)

    def test_sluice_lever_retains_tilt_and_opens_bulkhead(self) -> None:
        import mujoco
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import RouteKanalEnv

        env = RouteKanalEnv(make_layout(0), Game())
        env.reset()
        env.game.happen("seesaw_tipped", blocks=3)
        env.game.happen("battery_1_seated", battery="battery_1")
        env.game.happen("battery_2_seated", battery="battery_2")
        env.game.happen("forcefield_deactivated", slide_m=0.84)

        # Swing hinged lever to 1.15 rad and release; frictionloss must retain tilt past detent!
        env.data.qpos[env.lever_qadr] = 1.15
        mujoco.mj_forward(env.model, env.data)
        env.wait_seconds(1.4, label="lever_retain")
        self.assertGreater(env.lever_angle_rad(), 0.85)
        self.assertTrue(env.game.sluice_lever_latched)
        self.assertTrue(env.game.sluice_gate_open)
        self.assertGreater(min(env.bulkhead_slides_m()), 0.72)

    def test_win_and_lose_same_skills_seed_0(self) -> None:
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import RouteKanalEnv
        from policies import plans

        lay = make_layout(0)
        g_win = Game()
        env_w = RouteKanalEnv(lay, g_win)
        env_w.reset()
        plans.win(env_w)
        self.assertTrue(g_win.completed)
        self.assertEqual(g_win.source_score, 6.0)
        self.assertEqual(g_win.benchmark_score, 100.0)
        self.assertEqual(g_win.prohibited_events, [])

        g_lose = Game()
        env_l = RouteKanalEnv(lay, g_lose)
        env_l.reset()
        plans.lose(env_l)
        self.assertFalse(g_lose.completed)
        self.assertTrue(g_lose.manhack_struck)
        self.assertEqual(g_lose.benchmark_score, 40.0)

        g_off = Game(off=("manhack_hazard_enforcement",))
        env_o = RouteKanalEnv(lay, g_off)
        env_o.reset()
        plans.lose(env_o)
        self.assertTrue(g_off.completed)
        self.assertLess(g_off.seconds, g_win.seconds)

    def test_shortcut_blocked_and_rule_off_ablation(self) -> None:
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import RouteKanalEnv
        from policies import plans

        lay = make_layout(0)
        g_on = Game()
        env_on = RouteKanalEnv(lay, g_on)
        env_on.reset()
        plans.shortcut(env_on)
        self.assertFalse(g_on.completed)
        self.assertIn("forcefield_bypass_attempt", g_on.prohibited_events)

        g_off = Game(off=("combine_interlock_enforcement",))
        env_off = RouteKanalEnv(lay, g_off)
        env_off.reset()
        plans.shortcut(env_off)
        self.assertTrue(g_off.completed)
        self.assertLess(g_off.seconds, 30.0)

    def test_agent_interface_observe_and_wait(self) -> None:
        from env.agent import RouteKanalAgentInterface

        iface = RouteKanalAgentInterface(seed=0, render_images=False)
        obs = iface.observe()
        self.assertEqual(obs["hud"]["source_score"], 0.0)
        res = iface.call_tool("wait_seconds", duration=0.5)
        self.assertTrue(res["ok"])
        self.assertAlmostEqual(res["observation"]["hud"]["seconds"], 0.5, places=2)
        iface.close()


if __name__ == "__main__":
    unittest.main()

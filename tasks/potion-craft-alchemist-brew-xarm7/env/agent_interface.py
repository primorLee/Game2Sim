"""Tool-calling and camera-observation interface so an external VLM or learned policy can play the task.

Provides ONLY what a human player sees (live RGB frames from the same MuJoCo renderer, robot joint
angles/velocities, and the visible HUD gauges: order effect, potion coordinates on the parchment map,
bottle health, coal heat, current tier, gold score, and elapsed seconds). Never exposes ground-truth
object XYZ poses, bone hazard radius, or whether a grasp holds (`references/robot.md`).
"""

import numpy as np


class ApothecaryAgentSession:
    """Interactive session wrapping `ApothecarySim` for a vision-language or tool-calling model."""

    def __init__(self, seed=0, robot_kind="panda", width=640, height=360):
        import mujoco
        from env.sim import ApothecarySim

        self.sim = ApothecarySim(seed=seed, robot_kind=robot_kind)
        self.renderer = mujoco.Renderer(self.sim.model, height=height, width=width)
        self.wrist_camera = "robot_d405_rgb" if robot_kind == "stretch3" else "robot_wrist_cam"

    def close(self):
        if self.renderer is not None:
            self.renderer.close()
            self.renderer = None

    def instruction(self):
        effect = self.sim.layout["effect"]
        return (
            f"Brew a strong Tier III {effect} potion on the Alchemist's Workbench. "
            "Grind herbs in the stone mortar to double their alchemy-map reach, drop herbs into the "
            "cast-iron cauldron, grasp and sweep the wooden spoon to stir along the queued path while "
            "avoiding the ivory skull bone hazard on the parchment chart, pour water from the brass ewer "
            "to pull radially back toward the origin, and press the hearth bellows twice to infuse."
        )

    def observe(self):
        """Return camera RGB arrays (from the same live MuJoCo renderer), joint telemetry, and HUD numbers."""
        self.renderer.update_scene(self.sim.data, camera="player_cam")
        player_rgb = self.renderer.render().copy()
        self.renderer.update_scene(self.sim.data, camera=self.wrist_camera)
        wrist_rgb = self.renderer.render().copy()

        g = self.sim.game
        return {
            "pictures": {
                "player_cam": player_rgb,
                "wrist_cam": wrist_rgb,
            },
            "robot": {
                "fingertip_xyz_m": np.round(self.sim.fingertip_midpoint(), 3).tolist(),
                "qpos": np.round(self.sim.data.qpos, 4).tolist(),
            },
            "hud": {
                "order_effect": g.effect,
                "required_tier": 3,
                "potion_map_xy": [round(g.potion_xy[0], 2), round(g.potion_xy[1], 2)],
                "bottle_health": round(g.health, 2),
                "coal_heat": round(g.coal_heat, 2),
                "current_tier": g.current_tier(),
                "source_score_gold": g.score,
                "seconds": round(g.seconds, 2),
                "over": g.over,
                "completed": g.completed,
            },
        }

    def tools(self):
        return [
            {"name": "move_hand", "args": {"x": "m", "y": "m", "z": "m", "tilt_rad": "rad (0 upright, 1.12 pour)"}},
            {"name": "set_gripper", "args": {"open": "bool"}},
            {"name": "sweep_hand_x", "args": {"center_x": "m", "y": "m", "z": "m", "amp_m": "m", "cycles": "int"}},
            {"name": "wait", "args": {"seconds": "0.1 to 5.0"}},
        ]

    def call_tool(self, name, **kwargs):
        """Execute one physical tool call and report only elapsed time and reached fingertip pose."""
        t_before = self.sim.game.seconds
        if name == "move_hand":
            xyz = [float(kwargs["x"]), float(kwargs["y"]), float(kwargs["z"])]
            tilt = float(kwargs.get("tilt_rad", 0.0))
            for _ in self.sim.move_to(xyz, tilt_rad=tilt, label="agent_move"):
                pass
        elif name == "set_gripper":
            for _ in self.sim.wait_s(0.35, grip_open=bool(kwargs["open"]), label="agent_gripper"):
                pass
        elif name == "sweep_hand_x":
            cx, y, z = float(kwargs["center_x"]), float(kwargs["y"]), float(kwargs["z"])
            amp = float(kwargs.get("amp_m", 0.045))
            cycles = max(1, min(6, int(kwargs.get("cycles", 2))))
            for c in range(cycles):
                for sign in (-1.0, 1.0):
                    for _ in self.sim.move_to([cx + sign * amp, y, z], timeout_s=1.2, label=f"agent_sweep_{c}"):
                        pass
        elif name == "wait":
            dur = max(0.05, min(5.0, float(kwargs.get("seconds", 0.5))))
            for _ in self.sim.wait_s(dur, label="agent_wait"):
                pass
        else:
            raise ValueError(f"unknown tool: {name!r}")

        return {
            "took_seconds": round(self.sim.game.seconds - t_before, 2),
            "reached_xyz_m": np.round(self.sim.fingertip_midpoint(), 3).tolist(),
            "over": self.sim.game.over,
        }

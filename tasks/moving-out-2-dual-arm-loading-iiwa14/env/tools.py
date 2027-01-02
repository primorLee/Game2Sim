"""Onboard feedback. All transforms come from a second, read-only render model."""

import mujoco as mj
import numpy as np

from .layout import DT, ITEMS
from .rules import DEADLINE
from .scene import scene

VIEWS = ("Lcam", "Lwrist", "Rcam", "Rwrist")


def visible():
    opt = mj.MjvOption()
    opt.geomgroup[3:] = 0
    return opt


def driver(joints, opening, vx=0.0, vy=0.0, turn=0.0):
    """One rover: seven radians, full jaw gap in metres, world m/s and rad/s."""
    return np.r_[joints, np.clip(opening, 0, 0.08) / 2, vx, vy, turn, 0.0]


def stay(obs):
    return np.concatenate([driver(obs["qpos"][i + 3 : i + 10], 0.076) for i in (0, 12)])


class Cameras:
    def __init__(self):
        self.m = scene(True)
        self.d = mj.MjData(self.m)
        self.opt = visible()
        self.renderer = mj.Renderer(self.m, width=480, height=320, max_geom=3000)

    def close(self):
        self.renderer.close()

    def act(self, policy, p, vel, game, k):
        self.d.qpos[:] = p
        mj.mj_forward(self.m, self.d)
        images = {}
        for name in VIEWS:
            self.renderer.update_scene(self.d, camera=name, scene_option=self.opt)
            images[name] = self.renderer.render()
        obs = {
            "rgb": images,
            "qpos": p[:24].copy(),
            "qvel": vel[:24].copy(),
            "instruction": f"Move all {len(ITEMS)} loose items into the truck. Get the cabinet past the green line and release every item on a marked stand before time runs out.",
            "seconds_left": None
            if "deadline" in game.off
            else round(DEADLINE - k * DT, 3),
            "score": 100 * len(game.credit) / len(ITEMS),
        }
        action = np.asarray(policy(obs), dtype=float).copy()
        if action.shape != (24,) or not np.isfinite(action).all():
            raise ValueError(
                "Return a pair of driver() vectors concatenated into 24 finite values"
            )
        return action

"""Read actual travel and forces, and apply the local fixture drives."""

from functools import lru_cache
from math import atan2, degrees, hypot

import numpy as np

from . import hand as tool
from .course import LINKS, BALLS


@lru_cache(maxsize=192)
def actor(k):
    from pxr import PhysicsSchemaTools

    return str(PhysicsSchemaTools.intToSdfPath(k)).rsplit("/", 1)[-1]


class Rack:
    def __init__(self, body, scene):
        self.b = body
        self.x = scene["x"]
        self.y = scene["bay"]
        self.deck = [body.view.create_rigid_body_view("/World/" + key) for key in LINKS]
        self.balls = body.view.create_rigid_body_view("/World/ball*")
        order = [BALLS.index(p.rsplit("/", 1)[-1]) for p in self.balls.prim_paths]
        if len(order) != 36:
            raise RuntimeError(str(order))
        self.order = np.argsort(order)
        self.idx = np.array([0], dtype=np.int32)
        self.push = np.zeros((1, 3), np.float32)
        self.armed = [False, False]
        self.feed = 0
        self.j = np.zeros((3, 5))
        self.feet = np.zeros(4)
        from .body import FEET

        self.soles = FEET
        self.actors = set()
        self.link_log = []
        self.update()

    def update(self):
        self.state = np.stack([v.get_transforms()[0] for v in self.deck])
        self.slide = self.state[:, 0].astype(float) - self.x
        self.angle = degrees(2 * atan2(self.state[2, 4], self.state[2, 6]))

    def loads(self):
        return self.balls.get_transforms()[self.order, :3]

    def outboard(self, xyz):
        p = xyz - (self.x, self.y, 0.0)
        return (
            (p[:, 0] > -0.140)
            & (p[:, 0] < 0.430)
            & (np.abs(p[:, 1]) < 0.222)
            & (p[:, 2] > 0.266)
            & (p[:, 2] < 0.38)
        )

    def inbox(self, xyz):
        p = xyz - (self.x, self.y, 0.0)
        return (
            (np.abs(p[:, 0]) < 0.111)
            & (np.abs(p[:, 1]) < 0.106)
            & (p[:, 2] > 0.526)
            & (p[:, 2] < 0.652)
        )

    def before(self):
        for i, link in enumerate(self.deck):
            if i == 2 or (i < 2 and not self.armed[i]):
                continue
            if i < 2:
                # Detent force after the pawl catches.
                f = min(17.0, max(0.0, 300.0 * (0.140 - self.slide[i])))
            elif i - 3 < self.feed:
                f = min(9.0, max(0.0, 150.0 * (0.174 - self.slide[i])))
            else:
                continue
            self.push[0, 0] = f
            link.apply_forces_and_torques_at_position(self.push, None, None, self.idx, True)

    def contacts(self):
        self.j.fill(0.0)
        self.feet.fill(0.0)
        heads, pts = self.b.sim.get_contact_report()
        for h in heads:
            if not h.num_contact_data:
                continue
            a = actor(h.actor0)
            b = actor(h.actor1)
            if (a in self.soles and b == "deck") or (b in self.soles and a == "deck"):
                foot = a if b == "deck" else b
                self.feet[self.soles.index(foot)] += sum(
                    abs(pts[k].impulse[2])
                    for k in range(
                        h.contact_data_offset, h.contact_data_offset + h.num_contact_data
                    )
                )
                continue
            if b in LINKS[:3]:
                a, b = b, a
            if a not in LINKS[:3] or b not in self.b.names:
                continue
            if "_hand_" in b or b.endswith("_finger"):
                col = int(b.startswith("right"))
            elif b == "hand":
                col = 2
            elif "_wrist_" in b:
                col = 3
            else:
                col = 4
            j = sum(
                hypot(*pts[idx].impulse)
                for idx in range(h.contact_data_offset, h.contact_data_offset + h.num_contact_data)
            )
            self.j[LINKS.index(a), col] += j
            if j > 1e-6:
                self.actors.add(b)
                if tool.DEX3:
                    self.link_log.append((self.b.n, LINKS.index(a), self.b.names.index(b), j))
        self.update()
        return self.j

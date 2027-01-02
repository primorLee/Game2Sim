"""One deterministic CPU PhysX scene. Only position, velocity and force drives change."""

from functools import lru_cache
from math import sqrt
import numpy as np
from pxr import UsdUtils, PhysicsSchemaTools
from omni.physx import get_physx_simulation_interface
import omni.physics.tensors as tensors
from .layout import DT, LOOSE, ROWS
from .robot import NAMES, HUBS, FINGERS, KP, WHEEL
from . import model
from .stage import make


@lru_cache(maxsize=512)
def path(code):
    return (
        str(PhysicsSchemaTools.intToSdfPath(code))
        .removeprefix("/World/")
        .removeprefix("Items/")
    )


class World:
    def __init__(self, s, dt=DT, ids=(0, 1), grip_mu=1.10):
        self.ids = tuple(ids)
        self.dt = dt
        self.n = 0
        self.stage = make(s, dt, ids, grip_mu)
        self.cache = UsdUtils.StageCache.Get()
        self.key = self.cache.Insert(self.stage).ToLongInt()
        self.sim = get_physx_simulation_interface()
        self.sim.attach_stage(self.key)
        try:
            self.sim.simulate(dt, 0.0)
            self.sim.fetch_results()
            v = self.view = tensors.create_simulation_view("numpy", self.key)
            v.set_subspace_roots("/")
            a = self.arm = v.create_articulation_view("/World/Rig*/chassis")
            self.gates = [
                v.create_articulation_view("/World/bolts" + str(i)) for i in range(2)
            ]
            if any(g.count != 1 or g.max_dofs != 1 for g in self.gates):
                raise RuntimeError("gate drive missing")
            self.items = v.create_rigid_body_view("/World/Items/*")
            if list(a.prim_paths) != ["/World/Rig" + str(i) + "/chassis" for i in ids]:
                raise RuntimeError(a.prim_paths)
            self.names = [x.rsplit("/", 1)[1] for x in self.items.prim_paths]
            self.order = [self.names.index(k) for k in LOOSE]
            meta = a.shared_metatype
            self.links = list(meta.link_names)
            self.dofs = list(meta.dof_names)
            self.base = self.links.index("chassis")
            self.hand = self.links.index("hand")
            self.joints = np.array([self.dofs.index(k) for k in NAMES])
            self.wheels = np.array([self.dofs.index(k) for k in HUBS])
            self.act = self.joints[:7]
            self.fing = self.joints[7:]
            self.idx = np.arange(a.count, dtype=np.int32)
            self.zero = np.zeros(1, dtype=np.int32)
            self.caps = a.get_dof_max_forces().copy()
            self.native = self.caps.copy()
            self.goal = np.zeros_like(self.caps)
            self.vel = np.zeros_like(self.goal)
            self.kp = np.array(KP)
            self.hits = {}
            self.read()
            self.nom = self.q[:, self.act].copy()
            self.jaw = self.q[:, self.fing].copy()
            self.speed = np.zeros(len(ids))
            self.effort = None
            self.force([8.0] * len(ids))
        except BaseException:
            self.close()
            raise

    def read(self):
        self.bodies = self.arm.get_link_transforms().copy()
        self.q = self.arm.get_dof_positions().copy()
        self.objects = self.items.get_transforms()[self.order]
        self.slide = np.array(
            [g.get_dof_positions()[0, 0] for g in self.gates], dtype=np.float32
        )

    def fire(self, i):
        """The detector can drive the door. The loose gems have no actuators."""
        self.gates[i].set_dof_position_targets(
            np.array([[0.102]], np.float32), self.zero
        )

    def force(self, limits):
        if not all(0.04 <= x <= 10.0 for x in limits):
            raise ValueError("force outside drive limits")
        target = np.asarray(
            [model.tool.caps(l) if model.DEX3 else [l, l] for l in limits]
        )
        self.caps[:, self.fing] = np.minimum(self.native[:, self.fing], target)
        self.arm.set_dof_max_forces(self.caps, self.idx)
        self.effort = np.array(limits)

    def advance(self, nom):
        a = self.arm
        g = a.get_gravity_compensation_forces()[:, 6:]
        self.goal[:, self.act] = nom + g[:, self.act] / self.kp
        self.goal[:, self.fing] = self.jaw
        self.vel[:, self.wheels] = -self.speed[:, None] / WHEEL
        self.vel[:, self.act] = (nom - self.nom) / self.dt
        self.nom = nom
        a.set_dof_position_targets(self.goal, self.idx)
        a.set_dof_velocity_targets(self.vel, self.idx)
        self.n += 1
        self.sim.simulate(self.dt, self.n * self.dt)
        self.sim.fetch_results()
        self.read()
        self._contact()

    def _contact(self):
        headers, points = self.sim.get_contact_report()
        self.hits.clear()
        for h in headers:
            if not h.num_contact_data:
                continue
            pair = tuple(sorted((path(h.actor0), path(h.actor1))))
            value = 0.0
            for j in range(
                h.contact_data_offset, h.contact_data_offset + h.num_contact_data
            ):
                f = points[j].impulse
                value += sqrt(f[0] ** 2 + f[1] ** 2 + f[2] ** 2)
            if value > 1e-8:
                self.hits[pair] = self.hits.get(pair, 0.0) + value / self.dt

    def contact(self, a, b):
        return self.hits.get(tuple(sorted((a, b))), 0.0)

    def observation(self):
        return dict(
            seconds=self.n * self.dt,
            q=self.q.tolist(),
            base_y=self.bodies[:, self.base, 1].tolist(),
            speed=self.arm.get_link_velocities()[:, self.base, 1].tolist(),
        )

    def close(self):
        self.gates = self.arm = self.items = self.view = None
        self.sim.detach_stage()
        self.cache.Erase(self.stage)

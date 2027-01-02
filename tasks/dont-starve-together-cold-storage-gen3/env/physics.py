"""Single-stage CPU PhysX integration through the Isaac physics tensor API."""

from functools import lru_cache
from math import sqrt
import numpy as np
import omni.physics.tensors as tensors
from omni.physx import get_physx_simulation_interface
from pxr import UsdUtils, PhysicsSchemaTools
from . import hand as tool
from .stage import make
from .platform import ARM, ROOT, FINGERS, NAMES, KP, HUBS, WHEEL
from .rules import FOOD, TOP, DT


@lru_cache(maxsize=256)
def _path(code):
    return str(PhysicsSchemaTools.intToSdfPath(code)).rsplit("/", 1)[-1]


def pad_center(p):
    x, y, z, w = p[3:]
    return p[:3] + (tool.TCP if tool.DEX3 else 0.1034) * np.array(
        [2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)]
    )


class World:
    """Only the force-limited drives change after reset. No state setters."""

    def __init__(self, start, friction=1.1, dt=DT):
        self.dt = dt
        self.stage = make(start, friction, dt)
        self.cache = UsdUtils.StageCache.Get()
        self.key = self.cache.Insert(self.stage).ToLongInt()
        self.sim = get_physx_simulation_interface()
        self.sim.attach_stage(self.key)
        try:
            # Kit adds articulations to the tensor view on the first physics step.
            # This unscored reset step is identical across all conditions.
            self.sim.simulate(self.dt, 0.0)
            self.sim.fetch_results()
            self.view = tensors.create_simulation_view("numpy", self.key)
            self.view.set_subspace_roots("/")
            self.arm = self.view.create_articulation_view(ROOT + "/chassis")
            self.food = self.view.create_rigid_body_view("/World/Food/*")
            self.button = self.view.create_rigid_body_view("/World/button")
            self.lid = self.view.create_rigid_body_view("/World/lid")
            if self.lid.count != 1:
                raise RuntimeError("missing lid")
            if (self.arm.count, self.food.count, self.button.count) != (1, 5, 1):
                raise RuntimeError("Missing rigid bodies or articulation")
            meta = self.arm.shared_metatype
            self.joints = np.array([list(meta.dof_names).index(x) for x in NAMES])
            self.wheels = np.array([list(meta.dof_names).index(x) for x in HUBS])
            self.speed = 0.0
            self.links = tuple(meta.link_names)
            self.base = self.links.index("chassis")
            self.hand = self.links.index("hand")
            names = [p.split("/")[-1] for p in self.food.prim_paths]
            self.indices = np.array([names.index(x) for x in FOOD])
            self.index = np.array([0], dtype=np.int32)
            self.target = np.zeros((1, len(NAMES) + 4), np.float32)
            self.vel = np.zeros_like(self.target)
            self.kp = np.array(KP)
            self.limit = self.arm.get_dof_max_forces().copy()
            self.effort = None
            self.n = 0
            self.hits = {}
            self.pad_log = []
            self.handle = np.zeros(2)
            self.touch = np.zeros((7, 2))
            self.support = np.zeros((5, 3))
            self._read()
            if not np.allclose(self.q, ARM["home"], atol=0.003):
                raise RuntimeError(f"Invalid home pose {self.q}")
        except BaseException:
            self.close()
            raise

    def _read(self):
        self.q = self.arm.get_dof_positions()[0, self.joints]
        self.pose = self.food.get_transforms()[self.indices]
        self.slide = float(self.lid.get_transforms()[0, 1]) - 0.0325
        self.stroke = TOP - 0.006 - float(self.button.get_transforms()[0, 2])

    def sense(self):
        tcp = pad_center(self.arm.get_link_transforms()[0, self.hand])
        return dict(
            y=float(self.arm.get_root_transforms()[0, 1]),
            velocity=float(self.arm.get_root_velocities()[0, 1]),
            q=self.q.copy(),
            tcp=tcp,
            width=self.opening(),
            touch=tuple(map(float, self.touch.sum(axis=0))),
            seconds=self.n * self.dt,
        )

    def opening(self):
        return tool.aperture(self.q[7:]) if tool.DEX3 else float(sum(self.q[7:]))

    def tick(self, q, vel, width, limit):
        a, idx = self.arm, self.joints
        g = a.get_gravity_compensation_forces()[0]
        if g.shape != (10 + len(NAMES),):
            raise RuntimeError("Expected floating-base, wheel and arm joint entries")
        self.target[0, idx[:7]] = q + g[6:][idx[:7]] / self.kp
        self.vel[0, self.wheels] = -self.speed / WHEEL
        self.target[0, idx[7:]] = (
            (width if isinstance(width, tuple) else tool.targets(width)) if tool.DEX3 else width / 2
        )
        self.vel[0, idx[:7]] = vel
        if self.effort != limit:
            self.limit[0, idx[7:]] = tool.caps(limit) if tool.DEX3 else limit
            a.set_dof_max_forces(self.limit, self.index)
            self.effort = limit
        a.set_dof_position_targets(self.target, self.index)
        a.set_dof_velocity_targets(self.vel, self.index)
        self.sim.simulate(self.dt, (self.n + 1) * self.dt)
        self.sim.fetch_results()
        self.n += 1
        self._read()
        self._contacts()

    def _contacts(self):
        self.touch.fill(0.0)
        self.handle.fill(0.0)
        self.support.fill(0.0)
        self.hits.clear()
        headers, points = self.sim.get_contact_report()
        for h in headers:
            if not h.num_contact_data:
                continue
            a, b = _path(h.actor0), _path(h.actor1)
            force = 0.0
            for i in range(h.contact_data_offset, h.contact_data_offset + h.num_contact_data):
                imp = points[i].impulse
                force += sqrt(imp[0] ** 2 + imp[1] ** 2 + imp[2] ** 2) / self.dt
            if force <= 1e-6:
                continue
            self.hits[(a, b)] = self.hits.get((a, b), 0.0) + force
            if a in FINGERS:
                a, b = b, a
            if b in FINGERS:
                side = min(FINGERS.index(b), 1)
                if tool.DEX3 and a in FINGERS:
                    continue
                if a == "lid":
                    self.handle[side] += force
                row = FOOD.index(a) if a in FOOD else (5 if a == "button" else 6)
                self.touch[row, side] += force
                if tool.DEX3 and (row < 6 or a == "lid"):
                    self.pad_log.append((self.n, row, FINGERS.index(b), force * self.dt))
            elif a in FOOD or b in FOOD:
                item, base = (a, b) if a in FOOD else (b, a)
                if base in ("rack", "salt", "ice"):
                    self.support[FOOD.index(item), ("rack", "salt", "ice").index(base)] += force

    def close(self):
        self.lid = self.button = self.arm = self.food = self.view = None
        self.sim.detach_stage()
        self.cache.Erase(self.stage)

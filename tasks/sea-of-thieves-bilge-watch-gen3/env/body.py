"""Mobile Gen3 with diagonal wheel motors and four passive roller axes."""

import numpy as np
import omni.physics.tensors as tensors
from omni.physx import get_physx_simulation_interface
from pxr import Gf, Usd, UsdShade, UsdUtils
from pxr import PhysxSchema as P
from pxr import UsdGeom as G
from pxr import UsdPhysics as U

from . import hand as tool
from .platform import arm, ROOT, HUBS, material, KP, NAMES, ARM, WHEEL, AXLE, HALF

DT = 0.002
FEET = HUBS


def locate(x, pos, rot=None):
    x.AddTranslateOp().Set(Gf.Vec3d(*pos))
    if rot is not None:
        x.AddOrientOp().Set(Gf.Quatf(*rot))
    return x.GetPrim()


def collision(prim, material=None):
    U.CollisionAPI.Apply(prim)
    c = P.PhysxCollisionAPI.Apply(prim)
    c.CreateRestOffsetAttr(0.0)
    c.CreateContactOffsetAttr(0.001)
    if material:
        UsdShade.MaterialBindingAPI.Apply(prim).Bind(
            material, UsdShade.Tokens.weakerThanDescendants, "physics"
        )


def box(stage, name, pos, dims):
    cube = G.Cube.Define(stage, "/World/" + name)
    cube.CreateSizeAttr(1.0)
    p = locate(cube, pos)
    cube.AddScaleOp().Set(Gf.Vec3f(*dims))
    collision(p)
    return p


def create(dt=DT):
    s = Usd.Stage.CreateInMemory()
    s.SetDefaultPrim(G.Xform.Define(s, "/World").GetPrim())
    G.SetStageUpAxis(s, "Z")
    G.SetStageMetersPerUnit(s, 1.0)
    U.SetStageKilogramsPerUnit(s, 1.0)
    scene = U.Scene.Define(s, "/World/physics")
    scene.CreateGravityDirectionAttr(Gf.Vec3f(0.0, 0.0, -1.0))
    scene.CreateGravityMagnitudeAttr(9.81)
    api = P.PhysxSceneAPI.Apply(scene.GetPrim())
    api.CreateTimeStepsPerSecondAttr(round(1 / dt))
    api.CreateEnableGPUDynamicsAttr(False)
    api.CreateBroadphaseTypeAttr("MBP")
    api.CreateSolverTypeAttr("TGS")
    api.CreateEnableEnhancedDeterminismAttr(True)
    api.CreateBounceThresholdAttr(0.2)
    api.CreateFrictionOffsetThresholdAttr(0.002)
    api.CreateFrictionCorrelationDistanceAttr(0.003)
    arm(s, material(s, "Pad", 1.1))
    return s


def inverse(quat, v):
    x, y, z, w = quat
    a = np.array([x, y, z])
    return v - 2 * w * np.cross(a, v) + 2 * np.cross(a, np.cross(a, v))


class Body:
    def __init__(self, stage, dt=DT):
        self.dt = dt
        self.stage = stage
        self.cache = UsdUtils.StageCache.Get()
        key = self.cache.Insert(stage).ToLongInt()
        self.sim = get_physx_simulation_interface()
        self.sim.attach_stage(key)
        self.sim.simulate(self.dt, 0.0)
        self.sim.fetch_results()
        self.view = tensors.create_simulation_view("numpy", key)
        self.view.set_subspace_roots("/")
        self.art = self.view.create_articulation_view(ROOT + "/chassis")
        self.hubs = self.view.create_rigid_body_view(ROOT + "/wheel*")
        if (self.art.count, self.hubs.count) != (1, 4):
            raise RuntimeError("Incomplete Ridgeback or Gen3")
        meta = self.art.shared_metatype
        self.chassis = list(meta.link_names).index("chassis")
        self.names = tuple(meta.link_names) + HUBS
        self.order = np.array([list(meta.dof_names).index(k) for k in NAMES])
        self.hub_order = np.array([HUBS.index(k.split("/")[-1]) for k in self.hubs.prim_paths])
        self.view_order = np.argsort(self.hub_order)
        self.index = np.array([0], dtype=np.int32)
        self.hub_ids = np.arange(4, dtype=np.int32)
        self.target = np.zeros((1, len(NAMES)), np.float32)
        self.vel = np.zeros_like(self.target)
        self.reaction = np.zeros((1, len(meta.link_names), 3), np.float32)
        self.drive = np.zeros(4)
        self.rotor = np.zeros(4)
        self.spin = np.zeros(4)
        self.kp = np.array(KP)
        self.n = 0
        self.read()
        if not np.allclose(self.q, ARM["home"], atol=0.006):
            raise RuntimeError("Bad initial joint state")
        self.prev = np.array(ARM["home"][:7], float)
        s = np.array([-1, 1, 1, -1])
        self.ax = np.column_stack((-s, np.ones(4), np.zeros(4)))
        cx = AXLE * np.array([1, 1, -1, -1])
        cy = HALF * np.array([1, -1, 1, -1])
        self.thrust = np.column_stack((np.ones(4), s, s * cx - cy)) / WHEEL
        self.command = np.zeros(4)
        self.speed = np.zeros(4)

    def read(self):
        self.q = self.art.get_dof_positions()[0, self.order]
        self.dq = self.art.get_dof_velocities()[0, self.order]

    def links(self):
        return np.vstack(
            (self.art.get_link_transforms()[0], self.hubs.get_transforms()[self.view_order])
        )

    def sense(self):
        p = self.art.get_root_transforms()[0].copy()
        v = self.art.get_root_velocities()[0].copy()
        return p, v, inverse(p[3:], v[3:]), inverse(p[3:], np.array([0, 0, -1.0]))

    def step(self, cmd):
        # Motor power is tau * diagonal relative speed. Apply equal and
        # opposite torques to wheel and frame. Traction only comes from contact.
        a = self.art
        x, y, z, w = a.get_root_transforms()[0, 3:]
        R = np.array(
            [
                [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
            ]
        )
        axes = self.ax @ R.T
        rel = self.hubs.get_velocities()[self.view_order, 3:] - a.get_root_velocities()[0, 3:]
        self.spin = (axes * rel).sum(axis=1)
        self.rotor += self.spin * self.dt
        self.command = np.clip(self.thrust @ cmd[:3], -17.0, 17.0)
        self.drive = np.clip(1.40 * (self.command - self.spin), -11.5, 11.5)
        tau = (self.drive[:, None] * axes).astype(np.float32)
        self.reaction[0, self.chassis] = -tau.sum(axis=0)
        self.hubs.apply_forces_and_torques_at_position(
            None, tau[self.hub_order], None, self.hub_ids, True
        )
        a.apply_forces_and_torques_at_position(None, self.reaction, None, self.index, True)
        g = a.get_gravity_compensation_forces()[0]
        if g.shape != (6 + len(NAMES),):
            raise RuntimeError("Expected a floating arm")
        j = self.order[:7]
        rate = np.array([1.38] * 4 + [1.72] * 3) * self.dt
        # Keep the seven joint increments synchronized, retaining tip pitch
        # even when the elbow reaches its motor speed limit.
        delta = np.asarray(cmd[3:10]) - self.prev
        q = self.prev + delta / max(1.0, np.max(np.abs(delta) / rate))
        self.target[0, j] = q + g[6:][j] / self.kp
        self.target[0, self.order[7:]] = cmd[10:] if tool.DEX3 else cmd[10] / 2
        self.vel[0, j] = (q - self.prev) / self.dt
        self.prev = q
        a.set_dof_position_targets(self.target, self.index)
        a.set_dof_velocity_targets(self.vel, self.index)
        self.sim.simulate(self.dt, (self.n + 1) * self.dt)
        self.sim.fetch_results()
        self.n += 1
        self.read()

    def close(self):
        self.hubs = self.art = self.view = None
        self.sim.detach_stage()
        self.cache.Erase(self.stage)

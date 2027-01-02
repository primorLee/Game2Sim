"""Floating base Unitree G1, commanded only by joint torques."""

import gzip
import json
from math import degrees
from pathlib import Path

import numpy as np
import omni.physics.tensors as tensors
from omni.physx import get_physx_simulation_interface
from pxr import Gf, Usd, UsdShade, UsdUtils
from pxr import PhysxSchema as P
from pxr import UsdGeom as G
from pxr import UsdPhysics as U

BASE = Path(__file__).resolve().parents[1]
ROBOT = json.loads(gzip.decompress((BASE / "assets/body.json.gz").read_bytes()))
DT = 0.002
FEET = ("left_ankle_roll_link", "right_ankle_roll_link")
ROOT = "/World/G1"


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
    foot = UsdShade.Material.Define(s, "/World/rubber")
    mat = U.MaterialAPI.Apply(foot.GetPrim())
    mat.CreateStaticFrictionAttr(1.0)
    mat.CreateDynamicFrictionAttr(0.95)
    mat.CreateRestitutionAttr(0.0)
    root = G.Xform.Define(s, ROOT).GetPrim()
    U.ArticulationRootAPI.Apply(root)
    art = P.PhysxArticulationAPI.Apply(root)
    art.CreateEnabledSelfCollisionsAttr(True)
    art.CreateSolverPositionIterationCountAttr(8)
    art.CreateSolverVelocityIterationCountAttr(2)
    art.CreateSleepThresholdAttr(0.0)
    art.CreateStabilizationThresholdAttr(0.0)
    for name, b in ROBOT["links"].items():
        path = ROOT + "/" + name
        p = locate(G.Xform.Define(s, path), b["home"], b["ori"])
        U.RigidBodyAPI.Apply(p)
        rb = P.PhysxRigidBodyAPI.Apply(p)
        rb.CreateLinearDampingAttr(0.0)
        rb.CreateAngularDampingAttr(0.0)
        if name in FEET:
            P.PhysxContactReportAPI.Apply(p).CreateThresholdAttr(0.0)
        mass = U.MassAPI.Apply(p)
        mass.CreateMassAttr(b["mass"])
        mass.CreateCenterOfMassAttr(Gf.Vec3f(*b["center"]))
        mass.CreateDiagonalInertiaAttr(Gf.Vec3f(*b["inertia"]))
        mass.CreatePrincipalAxesAttr(Gf.Quatf(*b["principal"]))
        for i, c in enumerate(b["shapes"]):
            dest = path + "/shape" + str(i)
            if c["kind"] == "hull":
                mesh = G.Mesh.Define(s, dest)
                mesh.CreatePointsAttr([Gf.Vec3f(*v) for v in c["vertices"]])
                mesh.CreateFaceVertexCountsAttr([3] * (len(c["faces"]) // 3))
                mesh.CreateFaceVertexIndicesAttr(c["faces"])
                mesh.CreateSubdivisionSchemeAttr("none")
                U.MeshCollisionAPI.Apply(mesh.GetPrim()).CreateApproximationAttr("convexHull")
            elif c["kind"] == "sphere":
                mesh = G.Sphere.Define(s, dest)
                mesh.CreateRadiusAttr(c["size"][0])
            else:
                mesh = G.Cylinder.Define(s, dest)
                mesh.CreateRadiusAttr(c["size"][0])
                mesh.CreateHeightAttr(2 * c["size"][1])
            collision(locate(mesh, c["pos"], c["rot"]), foot if name in FEET else None)
        if name == "pelvis":
            continue
        j = U.RevoluteJoint.Define(s, ROOT + "/" + b["joint"])
        j.CreateBody0Rel().SetTargets([ROOT + "/" + b["parent"]])
        j.CreateBody1Rel().SetTargets([path])
        j.CreateLocalPos0Attr(Gf.Vec3f(*b["pos"]))
        j.CreateLocalRot0Attr(Gf.Quatf(*b["rot"]))
        j.CreateLocalPos1Attr(Gf.Vec3f(0.0))
        j.CreateLocalRot1Attr(Gf.Quatf(1.0))
        j.CreateAxisAttr(b["axis"])
        j.CreateLowerLimitAttr(degrees(b["limits"][0]))
        j.CreateUpperLimitAttr(degrees(b["limits"][1]))
        api = P.PhysxJointAPI.Apply(j.GetPrim())
        api.CreateArmatureAttr(0.00035 if "_hand_" in name else 0.01)
        k = ROBOT["joints"].index(b["joint"])
        P.JointStateAPI.Apply(j.GetPrim(), "angular").CreatePositionAttr(degrees(ROBOT["home"][k]))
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
        self.art = self.view.create_articulation_view(ROOT)
        meta = self.art.shared_metatype
        self.names = tuple(meta.link_names)
        self.order = np.array([list(meta.dof_names).index(k) for k in ROBOT["joints"]])
        self.index = np.array([0], dtype=np.int32)
        self.buf = np.zeros((1, len(self.order)), np.float32)
        self.limit = np.array(ROBOT["torque"])
        self.kp = np.array(ROBOT["kp"])
        self.kd = np.array(ROBOT["kd"])
        self.arm_kp = np.tile([105.0, 85.0, 65.0, 88.0, 10.0, 9.0, 10.0], 2)
        self.arm_kd = np.tile([5.8, 5.0, 4.0, 3.2, 0.51, 0.51, 0.51], 2)
        self.n = 0
        self.read()
        if not np.allclose(self.q[:29], ROBOT["home"][:29], atol=0.003):
            raise RuntimeError(str(self.q))

    def read(self):
        self.q = self.art.get_dof_positions()[0, self.order]
        self.dq = self.art.get_dof_velocities()[0, self.order]

    def sense(self):
        p = self.art.get_root_transforms()[0].copy()
        v = self.art.get_root_velocities()[0].copy()
        return p, v, inverse(p[3:], v[3:]), inverse(p[3:], np.array([0, 0, -1.0]))

    def step(self, target, arm=None):
        torque = (target - self.q) * self.kp - self.dq * self.kd
        if arm is not None and arm[0] > 0.0:
            s = slice(15, 29)
            mix = arm[0]
            kp = self.kp[s] + mix * (self.arm_kp - self.kp[s])
            kd = self.kd[s] + mix * (self.arm_kd - self.kd[s])
            gravity = self.art.get_gravity_compensation_forces()[0]
            if gravity.shape != (len(self.order) + 6,):
                raise RuntimeError(
                    (
                        "Expected floating-base gravity wrench plus joint torques",
                        gravity.shape,
                    )
                )
            compensation = gravity[6:][self.order[s]]
            des = (1.0 - mix) * target[s] + mix * np.asarray(arm[1:])
            torque[s] = (des - self.q[s]) * kp - self.dq[s] * kd + mix * compensation
        self.buf[0, self.order] = np.clip(torque, -self.limit, self.limit)
        self.art.set_dof_actuation_forces(self.buf, self.index)
        self.sim.simulate(self.dt, (self.n + 1) * self.dt)
        self.sim.fetch_results()
        self.n += 1
        self.read()

    def close(self):
        self.art = self.view = None
        self.sim.detach_stage()
        self.cache.Erase(self.stage)

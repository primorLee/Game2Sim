"""Repeat a 45 g drop and two friction controls. Separate CPU solvers."""
import argparse
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
DURATION=.5
MASS=.045
HALF=(.021,.019,.024)
ITERATIONS=8


def xpbd(gravity, z, mu, dt):
    import newton
    import warp as wp

    builder = newton.ModelBuilder(gravity=gravity)
    cfg = builder.ShapeConfig(density=MASS / (8 * math.prod(HALF)), mu=mu, gap=.0005,
                              mu_torsional=.005, mu_rolling=0., restitution=0.)
    body = builder.add_body(xform=wp.transform(wp.vec3(0., 0., z), wp.quat_identity()))
    builder.add_shape_box(body, hx=HALF[0], hy=HALF[1], hz=HALF[2], cfg=cfg)
    builder.add_ground_plane(cfg=cfg)
    model = builder.finalize(device="cpu")
    assert abs(float(model.body_mass.numpy()[body]) - MASS) < 1e-7
    solver = newton.solvers.SolverXPBD(model, iterations=ITERATIONS)
    pipeline = newton.CollisionPipeline(model)
    control, contacts = model.control(), pipeline.contacts()
    a, b = model.state(), model.state()
    points = []
    for _ in range(round(DURATION / dt)):
        a.clear_forces()
        pipeline.collide(a, contacts)
        solver.step(a, b, control, contacts, dt)
        a, b = b, a
        points.append(a.body_q.numpy()[body, :3].copy())
    return np.array(points, dtype=float)


def tgs(gravity,z,mu,dt):
    from omni.physx import get_physx_simulation_interface
    import omni.physics.tensors as tensors
    from pxr import Usd,UsdUtils,UsdPhysics as U,UsdGeom as G,PhysxSchema as P,Gf
    from env.stage import material,box,pose,dynamic
    stage=Usd.Stage.CreateInMemory()
    stage.SetDefaultPrim(G.Xform.Define(stage,'/World').GetPrim())
    G.SetStageMetersPerUnit(stage,1.)
    G.SetStageUpAxis(stage,'Z')
    U.SetStageKilogramsPerUnit(stage,1.)
    scene=U.Scene.Define(stage,'/World/Physics')
    scene.CreateGravityDirectionAttr(Gf.Vec3f(*gravity).GetNormalized())
    scene.CreateGravityMagnitudeAttr(9.81)
    api=P.PhysxSceneAPI.Apply(scene.GetPrim())
    api.CreateSolverTypeAttr('TGS')
    api.CreateEnableGPUDynamicsAttr(False)
    api.CreateBroadphaseTypeAttr('MBP')
    api.CreateTimeStepsPerSecondAttr(round(1/dt))
    api.CreateEnableEnhancedDeterminismAttr(True)
    api.CreateBounceThresholdAttr(.1)
    api.CreateFrictionOffsetThresholdAttr(.001)
    api.CreateFrictionCorrelationDistanceAttr(.001)
    mat=material(stage,'probe',mu)
    box(stage,'/World/surface',(0.,0.,-.025),(2.,2.,.05),mat)
    body=pose(G.Xform.Define(stage,'/World/portion'),(0.,0.,z))
    dynamic(body,MASS)
    box(stage,'/World/portion/case',(0.,0.,0.),tuple(2*v for v in HALF),mat)
    cache=UsdUtils.StageCache.Get()
    key=cache.Insert(stage).ToLongInt()
    sim=get_physx_simulation_interface()
    sim.attach_stage(key)
    samples=[]
    try:
        for k in range(round(DURATION/dt)):
            sim.simulate(dt,k*dt)
            sim.fetch_results()
            if k==0:
                view=tensors.create_simulation_view('numpy',key)
                view.set_subspace_roots('/')
                rb=view.create_rigid_body_view('/World/portion')
            samples.append(rb.get_transforms()[0,:3].copy())
    finally:
        rb=view=None
        sim.detach_stage()
        cache.Erase(stage)
    return np.asarray(samples,dtype=float)


def evaluate(solver):
    cases=[]
    for dt in (.002,.001):
        for label,angle,mu,z in [('drop',0.,1.,.165),('grip',20.,1.,.024),('slide',20.,.2,.024)]:
            a=math.radians(angle)
            gravity=(9.81*math.sin(a),0.,-9.81*math.cos(a))
            ideal=.5*max(0.,gravity[0]+mu*gravity[2])*DURATION**2
            p,q=(solver(gravity,z,mu,dt) for _ in range(2))
            if not np.isfinite(p).all() or not np.isfinite(q).all():
                raise ValueError('nonfinite trajectory')
            row=dict(case=label,dt=dt,mu=mu,slope_deg=angle,ideal_x_mm=round(1000*ideal,5),
                     x_mm=round(float(p[-1,0])*1000,5),z_mm=round(float(p[-1,2])*1000,5),
                     repeat_max_mm=round(float(np.linalg.norm(p-q,axis=1).max())*1000,6))
            if label=='drop':
                row['fall_100ms_mm']=round((z-float(p[round(.1/dt)-1,2]))*1000,5)
            cases.append(row)
    return cases


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('solver',choices=['newton','physx'])
    parser.add_argument('output',type=Path)
    arg=parser.parse_args()
    if arg.solver=='physx':
        from env.kit import boot,stop
        boot()
        run=tgs
        build='Isaac Sim 4.5.0 CPU TGS'
    else:
        from importlib.metadata import version
        os.environ['CUDA_VISIBLE_DEVICES']=''
        import warp as wp
        wp.config.kernel_cache_dir=os.getenv('WARP_CACHE_PATH',str(ROOT/'.cache/warp'))
        wp.config.log_level=wp.LOG_WARNING
        wp.init()
        wp.set_device('cpu')
        run=xpbd
        build='Newton '+version('newton')+' CPU XPBD, 8 iterations, Warp '+version('warp-lang')
    try:
        doc=dict(solver=build,mass_kg=MASS,dimensions_m=[2*d for d in HALF],
                 duration=DURATION,repeats=2,rows=evaluate(run))
        arg.output.parent.mkdir(exist_ok=True,parents=True)
        arg.output.write_text(json.dumps(doc,indent=2,allow_nan=False)+'\n')
        print('PROBE_OK',build,flush=True)
    finally:
        if arg.solver=='physx':
            stop()

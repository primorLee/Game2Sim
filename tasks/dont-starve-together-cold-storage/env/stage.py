"""Build a standalone SI/Z-up PhysX kitchen. All physics prims are authored here."""
import gzip
import json
from math import degrees, pi
from pathlib import Path
from pxr import Gf, PhysxSchema as P, Usd, UsdGeom as G, UsdPhysics as U, UsdShade, Vt
from .rules import PRESS, TOP, TRAVEL, FOOD, DT, HEIGHT, SLOTS

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
PANDA = json.loads(gzip.decompress((ASSETS/'panda.json.gz').read_bytes()))
ROOT = '/World/Panda'
FINGERS = ('left_finger','right_finger')
NAMES = tuple('joint'+str(i) for i in range(1,8))+('finger_joint1','finger_joint2')
KP = (4500.,4500.,3500.,3500.,2000.,2000.,2000.)
KD = tuple(k*.1 for k in KP)
MAX = (87.,87.,87.,87.,12.,12.,12.)


def pose(shape, xyz, quat=None):
    shape.AddTranslateOp().Set(Gf.Vec3d(*xyz))
    if quat is not None:
        shape.AddOrientOp().Set(Gf.Quatf(*quat))
    return shape.GetPrim()


def material(stage,name,mu):
    mat=UsdShade.Material.Define(stage, '/World/PhysicsMaterials/'+name)
    api=U.MaterialAPI.Apply(mat.GetPrim())
    api.CreateStaticFrictionAttr(float(mu))
    api.CreateDynamicFrictionAttr(float(mu))
    api.CreateRestitutionAttr(0.)
    return mat


def collision(prim,mat=None):
    U.CollisionAPI.Apply(prim)
    c=P.PhysxCollisionAPI.Apply(prim)
    c.CreateRestOffsetAttr(0.)
    c.CreateContactOffsetAttr(.0005)
    if mat:
        UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat,UsdShade.Tokens.weakerThanDescendants,'physics')
    G.Imageable(prim).CreatePurposeAttr('guide')


def box(stage,path,xyz,size,mat=None,quat=None):
    cube=G.Cube.Define(stage,path)
    cube.CreateSizeAttr(1.)
    prim=pose(cube,xyz,quat)
    cube.AddScaleOp().Set(Gf.Vec3f(*size))
    collision(prim,mat)
    return prim


def dynamic(prim,mass,report=False):
    U.RigidBodyAPI.Apply(prim)
    a=P.PhysxRigidBodyAPI.Apply(prim)
    a.CreateSleepThresholdAttr(0.)
    a.CreateStabilizationThresholdAttr(0.)
    a.CreateLinearDampingAttr(0.)
    a.CreateAngularDampingAttr(.05)
    a.CreateSolverPositionIterationCountAttr(16)
    a.CreateSolverVelocityIterationCountAttr(4)
    if report:
        P.PhysxContactReportAPI.Apply(prim).CreateThresholdAttr(0.)
    m=U.MassAPI.Apply(prim)
    m.CreateMassAttr(float(mass))
    return m


def connect(joint,parent,child,xyz,quat=(1.,0.,0.,0.)):
    if parent:
        joint.CreateBody0Rel().SetTargets([parent])
    joint.CreateBody1Rel().SetTargets([child])
    joint.CreateLocalPos0Attr(Gf.Vec3f(*xyz))
    joint.CreateLocalRot0Attr(Gf.Quatf(*quat))
    joint.CreateLocalPos1Attr(Gf.Vec3f(0.))
    joint.CreateLocalRot1Attr(Gf.Quatf(1.))


def drive(joint,kind,kp,kd,limit,target):
    d=U.DriveAPI.Apply(joint.GetPrim(),kind)
    d.CreateTypeAttr('force')
    d.CreateStiffnessAttr(float(kp))
    d.CreateDampingAttr(float(kd))
    d.CreateMaxForceAttr(float(limit))
    d.CreateTargetPositionAttr(float(target))
    d.CreateTargetVelocityAttr(0.)


def panda(stage,pad):
    root=G.Xform.Define(stage,ROOT).GetPrim()
    U.ArticulationRootAPI.Apply(root)
    a=P.PhysxArticulationAPI.Apply(root)
    a.CreateEnabledSelfCollisionsAttr(True)
    a.CreateSolverPositionIterationCountAttr(24)
    a.CreateSolverVelocityIterationCountAttr(4)
    a.CreateSleepThresholdAttr(0.)
    a.CreateStabilizationThresholdAttr(0.)
    for name,b in PANDA['links'].items():
        path=ROOT+'/'+name
        p=pose(G.Xform.Define(stage,path),b['xyz'],b['quat'])
        m=dynamic(p,b['mass'],name in FINGERS)
        m.CreateCenterOfMassAttr(Gf.Vec3f(*b['center']))
        m.CreateDiagonalInertiaAttr(Gf.Vec3f(*b['inertia']))
        m.CreatePrincipalAxesAttr(Gf.Quatf(*b['principal']))
        for i,c in enumerate(b['shapes']):
            shape=path+'/h'+str(i)
            if c['kind']=='box':
                box(stage,shape,c['xyz'],c['size'],pad,c['quat'])
            else:
                mesh=G.Mesh.Define(stage,shape)
                mesh.CreatePointsAttr([Gf.Vec3f(*v) for v in c['vertices']])
                mesh.CreateFaceVertexCountsAttr([3]*len(c['faces']))
                mesh.CreateFaceVertexIndicesAttr([v for f in c['faces'] for v in f])
                mesh.CreateSubdivisionSchemeAttr('none')
                cp=pose(mesh,c['xyz'],c['quat'])
                collision(cp)
                U.MeshCollisionAPI.Apply(cp).CreateApproximationAttr('convexHull')
        if name=='link0':
            connect(U.FixedJoint.Define(stage,ROOT+'/base'),None,path,(0.,0.,0.))
            continue
        parent=ROOT+'/'+b['parent']
        if 'joint' not in b:
            connect(U.FixedJoint.Define(stage,ROOT+'/wrist'),parent,path,b['offset'],b['orientation'])
            continue
        i=NAMES.index(b['joint'])
        jpath=ROOT+'/'+b['joint']
        rotary=i<7
        j=(U.RevoluteJoint if rotary else U.PrismaticJoint).Define(stage,jpath)
        connect(j,parent,path,b['offset'],b['orientation'])
        axis='Z' if rotary else 'Y'
        assert b['axis']==([0,0,1] if rotary else [0,1,0])
        j.CreateAxisAttr(axis)
        scale=180/pi if rotary else 1.
        j.CreateLowerLimitAttr(b['limits'][0]*scale)
        j.CreateUpperLimitAttr(b['limits'][1]*scale)
        home=PANDA['home'][i]*scale
        kind='angular' if rotary else 'linear'
        if rotary:
            drive(j,kind,KP[i]/scale,KD[i]/scale,MAX[i],home)
        else:
            drive(j,kind,260.,6.,10.,home)
        api=P.PhysxJointAPI.Apply(j.GetPrim())
        api.CreateMaxJointVelocityAttr(124.5 if rotary else .20)
        if hasattr(api,'CreateArmatureAttr'):
            api.CreateArmatureAttr(.10 if rotary else .005)
        if hasattr(P,'JointStateAPI'):
            P.JointStateAPI.Apply(j.GetPrim(),kind).CreatePositionAttr(home)


def make(start,friction=1.1):
    stage=Usd.Stage.CreateInMemory()
    stage.SetDefaultPrim(G.Xform.Define(stage,'/World').GetPrim())
    G.SetStageUpAxis(stage,'Z')
    G.SetStageMetersPerUnit(stage,1.)
    U.SetStageKilogramsPerUnit(stage,1.)
    scene=U.Scene.Define(stage,'/World/Physics')
    scene.CreateGravityDirectionAttr(Gf.Vec3f(0.,0.,-1.))
    scene.CreateGravityMagnitudeAttr(9.81)
    x=P.PhysxSceneAPI.Apply(scene.GetPrim())
    x.CreateEnableGPUDynamicsAttr(False)
    x.CreateBroadphaseTypeAttr('MBP')
    x.CreateSolverTypeAttr('TGS')
    x.CreateTimeStepsPerSecondAttr(round(1/DT))
    x.CreateEnableEnhancedDeterminismAttr(True)
    x.CreateBounceThresholdAttr(.1)
    x.CreateFrictionOffsetThresholdAttr(.001)
    x.CreateFrictionCorrelationDistanceAttr(.001)
    pad=material(stage,'Pad',friction)
    portion=material(stage,'Metal',1.)
    support=material(stage,'Board',.64)
    panda(stage,pad)
    box(stage,'/World/table',(.385,0.,-.025),(1.23,1.36,.05),support)
    box(stage,'/World/rack',(.451,-.238,.005),(.392,.126,.010),support)
    for label,cx,cy,sy in [('salt',.368,.0325,.23),('ice',.502,.032,.345)]:
        box(stage,'/World/'+label,(cx,cy,HEIGHT/2),(.114,sy,HEIGHT),support)
        for sign,tag in ((-1,'L'),(1,'R')):
            box(stage,'/World/'+label+tag,(cx+sign*.054,cy,HEIGHT+.004),(.006,sy,.008),support)
            box(stage,'/World/'+label+tag+'End',(cx,cy+sign*(sy/2-.002),HEIGHT+.004),(.105,.004,.008),support)
    for i,(x,y) in enumerate(SLOTS):
        if i not in (1,4):
            box(stage,'/World/ridge'+str(i),(x,y+.0575,HEIGHT+.002),(.106,.004,.004),support)
    for name in FOOD:
        path='/World/Food/'+name
        p=pose(G.Xform.Define(stage,path),start['positions'][name],(1.,0.,0.,0.))
        dynamic(p,.045,True)
        box(stage,path+'/case',(0.,0.,0.),(.042,.038,.048),portion)
    x,y=PRESS
    base=G.Cylinder.Define(stage,'/World/buttonBase')
    base.CreateRadiusAttr(.043)
    base.CreateHeightAttr(.034)
    collision(pose(base,(x,y,.017)),support)
    head=G.Xform.Define(stage,'/World/button')
    dynamic(pose(head,(x,y,TOP-.006)),.020,True)
    cap=G.Cylinder.Define(stage,'/World/button/cap')
    cap.CreateRadiusAttr(.026)
    cap.CreateHeightAttr(.012)
    collision(cap.GetPrim(),support)
    guide=U.PrismaticJoint.Define(stage,'/World/plunger')
    connect(guide,None,'/World/button',(x,y,TOP-.006))
    guide.CreateAxisAttr('Z')
    guide.CreateLowerLimitAttr(-TRAVEL)
    guide.CreateUpperLimitAttr(0.)
    drive(guide,'linear',400,2,100,0.)
    return stage

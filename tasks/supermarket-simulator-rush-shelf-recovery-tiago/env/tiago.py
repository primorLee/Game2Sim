"""Shared native PAL Robotics TIAGo MJCF integration for Game2Sim.

Source: google-deepmind/mujoco_menagerie, pal_tiago, fixed
75baad4273c9baa79bbafd158a96098831a96b3a, Apache-2.0. Retains published
link inertias, joint ranges, mesh geometry and arm/gripper force constraints.
The wheeled drive is a documented force-limited planar abstraction. No IK state
is written into the live scene; controller targets are applied through joints.
"""
from copy import deepcopy
from pathlib import Path
import xml.etree.ElementTree as ET

BASE_JOINTS=('base_x','base_y','base_yaw')
ARM_JOINTS=tuple(f'arm_{j}_joint' for j in range(1,8))
TORSO_JOINT='torso_lift_joint'
FINGER_JOINTS=('gripper_left_finger_joint','gripper_right_finger_joint')
HEAD_JOINTS=('head_1_joint','head_2_joint')
CONTROL_JOINTS=BASE_JOINTS+(TORSO_JOINT,)+ARM_JOINTS+FINGER_JOINTS+HEAD_JOINTS
CONTROL_ACTUATORS=tuple(n+'_cmd' for n in BASE_JOINTS)+tuple(n+'_position' for n in (TORSO_JOINT,))+tuple(f'arm_position_{i}_position' for i in range(1,8))+('gripper_left_finger_position','gripper_right_finger_position')+tuple(n+'_position' for n in HEAD_JOINTS)
FINGER_GEOMS=('tiago_left_finger','tiago_right_finger')
ARM_HOME=(.20,-1.34,-.20,1.94,-1.57,1.37,0.)
TORSO_HOME=.15

def resolve_assets(path=None):
    if path is not None: return Path(path).resolve()
    here=Path(__file__).resolve()
    for p in (here.parent/'pal_tiago',here.parents[1]/'downloads'/'tiago'):
        if (p/'tiago.xml').exists():return p.resolve()
    raise FileNotFoundError('Fetch the exact published pal_tiago tree')

def _ensure(root,name):
    result=root.find(name)
    if result is None:result=ET.SubElement(root,name)
    return result

def assemble(root, assets=None, *, nav_camera='nav_camera_rgb',head_camera='d435i_camera_rgb',wrist_camera='d405_rgb',site='hand_frame'):
    directory=resolve_assets(assets)
    native=ET.parse(directory/'tiago.xml').getroot()
    controller=ET.parse(directory/'tiago_position.xml').getroot()
    w=_ensure(root,'worldbody');defs=_ensure(root,'default');assets_dest=_ensure(root,'asset')
    name_map={}
    for obj in native.find('asset'):
        elem=deepcopy(obj); old=elem.get('name') or Path(elem.get('file')).stem; new='tiago_'+old
        name_map[(elem.tag,old)]=new;elem.set('name',new)
        if elem.tag=='mesh':elem.set('file',str((directory/'assets'/elem.get('file')).resolve()))
        assets_dest.append(elem)
    # Scope the upstream global robot defaults under a named class, avoiding
    # accidental changes to non-robot scene collision defaults.
    own=deepcopy(native.find('default'));own.set('class','tiago_native')
    for elem in own.iter('default'):
        if elem is not own: elem.set('class','tiago_'+elem.get('class'))
    defs.append(own)
    base=deepcopy(native.find('worldbody/body'));base.set('childclass','tiago_native')
    base.remove(base.find("joint[@name='reference']"))
    for i,(name,kind,axis,damp) in enumerate(zip(BASE_JOINTS,('slide','slide','hinge'),('1 0 0','0 1 0','0 0 1'),('150','150','10'))):
        base.insert(i,ET.Element('joint',name=name,type=kind,axis=axis,damping=damp,limited='false'))
    for elem in base.iter():
        for attr in ('mesh','material'):
            old=elem.get(attr)
            if old is not None:elem.set(attr,name_map[(attr,old)])
        for attr in ('class','childclass'):
            old=elem.get(attr)
            if old is not None and not old.startswith('tiago_'):elem.set(attr,'tiago_'+old)
    # Explicit names for original finger meshes; native collision geometry is
    # retained. The friction coefficient represents a compliant rubber surface.
    for side,name in zip(('left','right'),FINGER_GEOMS):
        body=next(b for b in base.iter('body') if b.get('name')=='gripper_'+side+'_finger_link')
        # PAL hardware manual lists 40mm linear range per finger,
        # while original Menagerie MJCF uses 45mm; apply conservative OEM stop.
        j=body.find('joint');j.set('range','0 .040');j.set('margin','.0015');j.set('solreflimit','.016 1');j.set('solimplimit','.99 .9999 .0001')
        finger=body.find('geom');finger.set('name',name);finger.set('friction','1.1 .006 .001');finger.set('contype','1');finger.set('conaffinity','1')
    # Published wheel/caster geometry and inertias remain present. With planar
    # body motors instead of wheel torque commands, reduce only surface drag.
    for body in base.iter('body'):
        if 'wheel' in body.get('name','') or 'caster' in body.get('name',''):
            for g in body.findall('geom'):g.set('friction','0.045 .001 .0001');g.set('priority','2')
    ET.SubElement(base,'camera',name=nav_camera,pos='.27 0 .64',xyaxes='0 -1 0 .14 0 1',fovy='70')
    head=next(b for b in base.iter('body') if b.get('name')=='head_2_link')
    c=head.find('camera');c.set('name',head_camera)
    hand=next(b for b in base.iter('body') if b.get('name')=='arm_7_link')
    # Native STL fingertip extends +0.295325 m from arm_7 frame after its
    # upstream transform. Place TCP within the grasp region, with local x
    # pointing down the fingers and y across the jaws.
    ET.SubElement(hand,'site',name=site,pos='0 0 .257',xyaxes='0 0 1 0 1 0',size='.001',group='4')
    ET.SubElement(hand,'camera',name=wrist_camera,pos='.065 0 .170',xyaxes='0 1 0 .8 0 .6',fovy='78')
    w.append(base)
    contact_dest=_ensure(root,'contact')
    for e in native.find('contact'):contact_dest.append(deepcopy(e))
    actuator_dest=_ensure(root,'actuator')
    # This conservative base abstraction stays within declared speed/force
    # limits with a smooth commanded motion profile in each task controller.
    for name,kp,kv,force in [('base_x',6000,170,175),('base_y',6000,170,175),('base_yaw',650,35,18)]:
        ET.SubElement(actuator_dest,'position',name=name+'_cmd',joint=name,kp=str(kp),kv=str(kv),forcerange=f'-{force} {force}',forcelimited='true')
    for e0 in controller.find('actuator'):
        if e0.tag=='velocity':continue
        e=deepcopy(e0)
        e.attrib.pop('class',None)
        # Preserve the published actuator kp, inheritrange and force ranges;
        # inline upstream class dampratio except where explicit kv is provided.
        if 'kv' not in e.attrib:e.set('dampratio','1')
        if e.get('name','').startswith('gripper_'):e.set('kv','110')
        e.set('forcelimited','true');actuator_dest.append(e)
    opt=_ensure(root,'option');opt.set('cone','elliptic');opt.set('impratio','50');opt.set('noslip_iterations','20')
    return ET.tostring(root,encoding='unicode')

class TiagoIK:
    """Damped least-squares native forward-kinematics IK in independent MjData.

    Target is a world-frame TCP pose at the selected planar base pose. Returns
    torso position plus 7 arm joints, never mutating live MjData or teleporting
    links/objects. A task should send those through its limited position motors.
    """
    def __init__(self,model,site='hand_frame'):
        import mujoco as mj, numpy as np
        self.mj,self.np=mj,np; self.model=model; self.data=mj.MjData(model); self.site=model.site(site).id
        keys=(TORSO_JOINT,)+ARM_JOINTS
        self.ids=np.array([model.joint(n).id for n in keys]);self.qadr=model.jnt_qposadr[self.ids];self.dof=model.jnt_dofadr[self.ids]
        self.bounds=np.array(model.jnt_range[self.ids]);self.base_qadr=np.array([model.jnt_qposadr[model.joint(n).id] for n in BASE_JOINTS])
        self.finger_qadr=np.array([model.jnt_qposadr[model.joint(n).id] for n in FINGER_JOINTS]);self.base_default=np.zeros(3)
        self.jacp=np.zeros((3,model.nv)); self.jacr=np.zeros((3,model.nv)); self.cache={}
    def solve(self,xyz,rotation=None,initial=None,base=(0.,0.,0.),tol=.0025):
        np,mj,d=self.np,self.mj,self.data
        target=np.asarray(xyz,dtype=float); rot=np.eye(3) if rotation is None else np.asarray(rotation,dtype=float).reshape(3,3)
        key=tuple(np.round(np.r_[target,rot.ravel(),base],5))
        if key in self.cache:return self.cache[key].copy()
        quat=np.zeros(4);mj.mju_mat2Quat(quat,rot.ravel());current_quat=np.zeros(4);err_rot=np.zeros(3)
        d.qpos[self.base_qadr]=base;d.qpos[self.finger_qadr]=.0378
        home=np.array([TORSO_HOME,*ARM_HOME]); start=home if initial is None else np.asarray(initial,dtype=float)
        guesses=[start,home,np.array([.10,1.5,-.75,-1.5,1.3,-.6,.35,.2]),np.array([.10,1.2,.2,-1.6,1.4,-.5,-.2,.2]),np.array([.08,1.9,-.25,-2.6,.9,.2,.8,-.7]),np.array([.20,.7,-.9,-2.2,1.6,.5,.6,-.7])]
        rng=np.random.default_rng(408)
        guesses.extend(rng.uniform(self.bounds[:,0],self.bounds[:,1]) for _ in range(8))
        best=(float('inf'),home.copy())
        for guess in guesses:
            q=np.clip(guess,self.bounds[:,0],self.bounds[:,1])
            for _ in range(125):
                d.qpos[self.qadr]=q;mj.mj_kinematics(self.model,d);mj.mj_comPos(self.model,d)
                mj.mju_mat2Quat(current_quat,d.site_xmat[self.site]);mj.mju_subQuat(err_rot,quat,current_quat)
                rworld=d.site_xmat[self.site].reshape(3,3)@err_rot
                error=np.r_[target-d.site_xpos[self.site],.30*rworld]
                size=np.linalg.norm(error)
                if size<best[0]:best=(float(size),q.copy())
                if size<tol:break
                mj.mj_jacSite(self.model,d,self.jacp,self.jacr,self.site)
                J=np.vstack([self.jacp[:,self.dof],.30*self.jacr[:,self.dof]])
                # Normalize the slide update to keep step size reasonable in
                # meters versus radians. The update remains purely kinematic.
                scales=np.array([.18,1,1,1,1,1,1,1]); Js=J*scales
                dq=scales*(Js.T@np.linalg.solve(Js@Js.T+.0015*np.eye(6),error))
                q=np.clip(q+np.clip(dq,np.r_[-.035,np.full(7,-.18)],np.r_[.035,np.full(7,.18)]),self.bounds[:,0],self.bounds[:,1])
            if best[0]<tol:break
        if best[0]>tol:raise ValueError(f'Native TIAGo TCP target not reached: residual {best[0]:.6f} for {target.tolist()}')
        self.cache[key]=best[1].copy();return best[1].copy()

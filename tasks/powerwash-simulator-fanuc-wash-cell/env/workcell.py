"""FANUC wash-cell feasibility prototype. No trial-time object state writes."""
import argparse, copy, pathlib, xml.etree.ElementTree as ET
import numpy as np
import mujoco as mj
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from PIL import Image
ROOT=pathlib.Path(__file__).resolve().parents[1]
ASSETS=ROOT/'downloads'/'menagerie'
ROBOT='ur10e' if ROOT.name.endswith('-ur10e') else 'ur5e' if ROOT.name.endswith('-ur5e') else 'fanuc'
ARM_FOLDER={'fanuc':'fanuc_crx5ia','ur5e':'universal_robots_ur5e','ur10e':'universal_robots_ur10e'}[ROBOT]
ARM_XML={'fanuc':'crx5ia.xml','ur5e':'ur5e.xml','ur10e':'ur10e.xml'}[ROBOT]

def add(parent,tag,**attrs):
    return ET.SubElement(parent,tag,{k:str(v) for k,v in attrs.items()})

def layout(seed):
    rng=np.random.default_rng(seed)
    dx,dy=rng.uniform(-.007,.007,2)
    ys=np.array([-.015,.335])+rng.uniform(-.013,.013,2)
    zs=np.array([.39,.51,.63])+rng.uniform(-.010,.010,3)
    return dict(tool_x=.47+dx,tool_y=-.26+dy,ys=ys,zs=zs,flange_y=.18+rng.uniform(-.012,.012))

def model_xml(seed=0, visual=True):
    L=layout(seed)
    r=ET.parse(ASSETS/ARM_FOLDER/ARM_XML).getroot()
    g=ET.parse(ASSETS/'robotiq_2f85/2f85.xml').getroot()
    # Keep the upstream articulated geometry and actuators; namespace gripper defaults/assets.
    for section,folder,root in [('arm',ARM_FOLDER,r),('grip','robotiq_2f85',g)]:
        for e in root.iter('mesh'):
            if 'file' in e.attrib:
                path=ASSETS/folder/'assets'/e.get('file')
                e.set('file',str(path))
                if section=='grip': e.set('name','g_'+path.stem)
    for e in g.iter():
        for k in ['class','childclass','material','mesh']:
            if k in e.attrib: e.set(k,'g_'+e.get(k))
        if e.tag=='material' and 'name' in e.attrib:e.set('name','g_'+e.get('name'))
    r.find('default').append(g.find('default/default'))
    for e in g.find('asset'):r.find('asset').append(e)
    mount=g.find('worldbody/body')
    if ROBOT=='fanuc':
        flange=r.find(".//body[@name='J6_link']")
        mount.set('pos','0.152 0 0');mount.set('quat','0.70710678 0 0.70710678 0')
    else:
        flange=r.find(".//body[@name='wrist_3_link']")
        attach=flange.find("site[@name='attachment_site']")
        mount.set('pos',attach.get('pos'));mount.set('quat',attach.get('quat'))
        # UR and Robotiq both have a body named base.
        mount.find("body[@name='base']").set('name','gripper_base')
        for elt in g.iter():
            for key in ('body1','body2'):
                if elt.get(key)=='base':elt.set(key,'gripper_base')
    flange.append(mount)
    for section in ('contact','actuator','equality','tendon'):
        dst=r.find(section)
        if dst is None:dst=add(r,section)
        for e in g.find(section):dst.append(e)
    r.remove(r.find('keyframe'))
    opt=r.find('option');opt.attrib.update(timestep='0.002',cone='elliptic',impratio='10')
    r.find('compiler').attrib.pop('meshdir',None)
    world=r.find('worldbody')
    base=world.find('body')
    base.set('pos','0 0 0.25')
    # Simulated wrist-mounted inspection camera, not an external view.
    gripbase=mount.find('body')
    add(gripbase,'camera',name='wrist_cam',pos='.095 .060 .025',xyaxes='0 1 0 .19 0 -.98',fovy=76)
    add(gripbase,'geom',name='wrist_camera_housing',type='box',pos='.075 .060 .025',size='.015 .022 .017',rgba='.08 .12 .14 1',contype=0,conaffinity=0,group=2)
    add(base,'geom',name='camera_bracket',type='box',pos='-.10 -.35 .66',size='.024 .23 .02',rgba='.15 .2 .22 1',contype=0,conaffinity=0,group=2)
    add(base,'geom',name='camera_housing',type='box',pos='-.14 -.58 .66',size='.035 .035 .035',rgba='.12 .16 .18 1',contype=0,conaffinity=0,group=2)
    add(base,'camera',name='robot_cam',pos='-.10 -.58 .66',xyaxes='.66 -.75 0 .31 .27 .91',fovy=78)
    vis=add(r,'visual');add(vis,'global',offwidth=1280,offheight=720);add(vis,'headlight',ambient='0.15 0.15 0.15',diffuse='0.35 0.35 0.35')
    a=r.find('asset')
    add(a,'texture',name='floor_tex',type='2d',builtin='checker',rgb1='0.19 0.22 0.24',rgb2='0.23 0.26 0.28',width=512,height=512)
    add(a,'material',name='floor_mat',texture='floor_tex',texrepeat='6 6',reflectance='.05')
    texpath=pathlib.Path(__file__).with_name('brushed_steel.png')
    add(a,'texture',name='steel_tex',type='2d',file=str(texpath))
    add(a,'material',name='steel',texture='steel_tex',texrepeat='1 1',rgba='0.58 0.62 0.65 1',specular='.45',shininess='.45')
    add(a,'material',name='darksteel',rgba='0.14 0.19 0.21 1')
    def box(name,p,s,rgba=None,mat=None,**kw):
        attrs=dict(name=name,type='box',pos=p,size=s,**kw)
        if rgba:attrs['rgba']=rgba
        if mat:attrs['material']=mat
        return add(world,'geom',**attrs)
    add(world,'geom',name='ground',type='plane',size='3 3 .1',material='floor_mat')
    box('pedestal','0 0 .125','.15 .15 .125',mat='darksteel')
    box('worktop','.56 0 .24','.39 .48 .02',mat='steel')
    for i,x in enumerate([.22,.90]):
        for j,y in enumerate([-.42,.42]):box(f'leg{i}{j}',f'{x} {y} .11','.023 .023 .11',mat='darksteel')
    # Original wash fixture: vertical dirty surfaces on a U-shaped stainless steel assembly.
    box('back_panel','.91 .18 .51','.02 .27 .25',mat='steel')
    box('flange',f'.76 {L["flange_y"]} .54','.13 .025 .22',mat='darksteel')
    box('splash_guard','.58 .47 .42','.39 .012 .16',mat='steel')
    # Draw dirt as noncolliding visual indicators; actual scoring in later stage from ray hits.
    rng=np.random.default_rng(seed)
    for side,y in enumerate(L['ys']):
        for row,z in enumerate(L['zs']):
            for i,dy in enumerate([-.012,0,.012]):
                for j,dz in enumerate([-.012,0,.012]):
                    color=f'{rng.uniform(.25,.40):.3f} {rng.uniform(.17,.25):.3f} .10 1'
                    add(world,'geom',name=f'dirt_{side}_{row}_{i}_{j}',type='ellipsoid',pos=f'.888 {y+dy} {z+dz}',size='.0015 .008 .008',rgba=color,contype=0,conaffinity=0,group=2)
    # A real spring-loaded washer-enable button; it must be depressed by the robot.
    box('control_housing','.37 -.41 .28','.045 .036 .019',mat='darksteel')
    switch=add(world,'body',name='washer_switch',pos='.37 -.41 .319')
    add(switch,'joint',name='washer_switch_travel',type='slide',axis='0 0 -1',range='0 .015',stiffness=110,damping=2,springref=0)
    add(switch,'geom',name='washer_switch_cap',type='cylinder',size='.024 .009',mass='.03',rgba='.96 .65 .06 1',friction='.8 .01 .001')
    # Stand and a freestanding tool with flat gripping faces, no attachment to the robot.
    box('tool_tray','.47 -.26 .267','.09 .10 .007',mat='darksteel')
    for i,y in enumerate([-.355,-.165]):
        box(f'tray_lip{i}',f'.47 {y} .278','.09 .005 .011',mat='steel')
    nozzle=add(world,'body',name='nozzle',pos=f'{L["tool_x"]} {L["tool_y"]} .274')
    add(nozzle,'freejoint',name='nozzle_free')
    add(nozzle,'geom',name='tool_foot',type='box',size='.028 .024 .008',pos='0 0 .008',mass='.08',rgba='.13 .18 .19 1')
    add(nozzle,'geom',name='tool_grip',type='box',size='.023 .019 .045',pos='0 0 .060',mass='.12',rgba='.12 .28 .32 1',friction='1.2 .01 .001')
    add(nozzle,'geom',name='tool_barrel',type='cylinder',size='.016 .065',pos='.057 0 .108',quat='.70710678 0 .70710678 0',mass='.045',material='steel')
    add(nozzle,'geom',name='tool_tip',type='cylinder',size='.021 .013',pos='.13 0 .108',quat='.70710678 0 .70710678 0',mass='.01',rgba='.9 .65 .10 1')
    add(nozzle,'site',name='jet_origin',pos='.144 0 .108',size='.004',rgba='0 .6 1 1')
    add(nozzle,'site',name='jet_direction',pos='.244 0 .108',size='.001',rgba='0 .6 1 0')
    # Realistic corner: enclosure wall, base rails, visible luminaires, original geometry.
    if visual:
        box('rear_wall','1.40 0 .80','.025 1.1 .80',rgba='.36 .40 .41 1')
        box('side_wall','.25 .85 .8','1.15 .025 .80',rgba='.38 .42 .43 1')
        box('rail_top','1.365 0 1.25','.023 1.10 .025',mat='darksteel')
        box('rail_bottom','1.365 0 .2','.023 1.1 .025',mat='darksteel')
        for i,y in enumerate([-.70,0,.70]):
            box(f'post_{i}',f'1.365 {y} .8','.028 .028 .8',mat='darksteel')
        for i,y in enumerate([-.42,.43]):
            box(f'luminaire{i}',f'.52 {y} 1.5','.47 .035 .015',rgba='.93 .95 1 1',contype=0,conaffinity=0)
        for i in range(18):
            box(f'marking{i}',f'{-.45+i*.07} -.60 .004','.025 .025 .003',rgba='.88 .65 .12 1',contype=0,conaffinity=0)
    # Visible fasteners, drain grate and reinforcement rails are original decorative geometry.
    if visual:
        for i,y in enumerate([-.055,.415]):
            for j,z in enumerate([.29,.73]):
                add(world,'geom',name=f'bolt_{i}_{j}',type='cylinder',pos=f'.886 {y} {z}',quat='.70710678 0 .70710678 0',size='.008 .003',material='darksteel',contype=0,conaffinity=0,group=2)
        box('drain_channel','.70 -.41 .262','.19 .027 .002',mat='darksteel',contype=0,conaffinity=0)
        for i in range(12):
            box(f'drain_slot{i}',f'{.53+i*.029} -.41 .265','.004 .02 .0015',mat='steel',contype=0,conaffinity=0)
        for i,y in enumerate([-.38,.38]):
            box(f'panel_frame{i}',f'.925 {y} .50','.025 .016 .22',mat='darksteel',contype=0,conaffinity=0)
    add(world,'light',pos='.55 -.45 1.48',dir='0 0 -1',diffuse='.95 .95 .95',specular='.3 .3 .3',directional='false')
    add(world,'light',pos='.6 .45 1.48',dir='0 0 -1',diffuse='.95 .95 .95',directional='false')
    add(world,'camera',name='overview',pos='-.55 -1.30 1.42',xyaxes='.79 -.61 0 .32 .42 .85',fovy=49)
    return ET.tostring(r,encoding='unicode')

def build(seed=0,visual=True):
    m=mj.MjModel.from_xml_string(model_xml(seed,visual));d=mj.MjData(m)
    if ROBOT=='fanuc':
        d.qpos[:6]=[0,-.35,.7,0,.35,0]
    else:
        d.qpos[:6]=[-1.5708,-1.5708,1.5708,-1.5708,-1.5708,0]
        mj.mj_forward(m,d)
        d.qpos[:6]=ik(m,d,np.array([.36,-.23,.55]),np.diag([1,-1,-1]))
    d.ctrl[:6]=d.qpos[:6]
    mj.mj_forward(m,d)
    return m,d

RECORD=None
def step(m,d):
    mj.mj_step(m,d)
    if RECORD is not None:RECORD(m,d)

def settle(m,d,t):
    for _ in range(round(t/m.opt.timestep)):step(m,d)

def ik(m,d,target,rotation):
    sid=m.site('pinch').id
    tmp=mj.MjData(m);tmp.qpos[:]=d.qpos
    lo=m.jnt_range[:6,0];hi=m.jnt_range[:6,1]
    def f(q):
        tmp.qpos[:6]=q;mj.mj_forward(m,tmp)
        R=tmp.site_xmat[sid].reshape(3,3)
        return np.r_[4*(tmp.site_xpos[sid]-target), Rotation.from_matrix(rotation@R.T).as_rotvec()]
    if ROBOT=='fanuc':
        guesses=[d.qpos[:6],np.array([-.3,.5,.8,0,-.7,0]),np.array([-.4,1.1,1.1,0,-.6,1.57])]
    else:
        guesses=[d.qpos[:6],np.array([-1.57,-1.57,1.57,-1.57,-1.57,0]),np.array([0,-1.57,1.57,-1.57,1.57,0]),np.array([0,-1.57,-1.57,-1.57,-1.57,0]),np.array([1.57,-1.57,1.57,-1.57,-1.57,1.57])]
    sols=[least_squares(f,np.clip(q,lo+1e-6,hi-1e-6),bounds=(lo,hi),max_nfev=150) for q in guesses]
    best=min(sols,key=lambda x:np.linalg.norm(x.fun)+.001*np.linalg.norm(x.x-d.qpos[:6]))
    if np.linalg.norm(best.fun)>0.01:raise RuntimeError(f'IK residual {best.fun}')
    return best.x

def move(m,d,target,R,t=2.):
    start=d.ctrl[:6].copy();end=ik(m,d,target,R)
    n=round(t/m.opt.timestep)
    for i in range(n):
        a=(i+1)/n;a=a*a*(3-2*a)
        d.ctrl[:6]=start+(end-start)*a
        step(m,d)
    settle(m,d,.35)
    print('position',np.round(d.site('pinch').xpos,4),'target',np.round(target,4),flush=True)

def render(m,d,path,camera):
    with mj.Renderer(m,height=720,width=1280) as renderer:
        opt=mj.MjvOption();opt.geomgroup[3]=0;opt.sitegroup[:]=0
        renderer.update_scene(d,camera=camera,scene_option=opt)
        Image.fromarray(renderer.render()).save(path)

def switch_pressed(m,d):
    """Require measurable switch displacement AND simultaneous robot contact."""
    travel=float(d.joint('washer_switch_travel').qpos[0])
    if travel<.009:return False
    cap=m.geom('washer_switch_cap').id
    excluded={0,m.body('nozzle').id,m.body('washer_switch').id}
    return any(
        (c.geom1==cap and m.geom_bodyid[c.geom2] not in excluded) or
        (c.geom2==cap and m.geom_bodyid[c.geom1] not in excluded)
        for c in d.contact
    )

"""Small native compliant assemblies from authored geometry.
Paper filter slats and mounted rubber tread sectors have real bounded joints,
finite inertia and passive restorative forces. No task state or goal is read.
"""
import math,tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
import pybullet as p

def inertia(m,ix=.000002,origin=(0,0,0),iy=None,iz=None):
    iy=ix if iy is None else iy;iz=ix if iz is None else iz
    return f'<inertial><origin xyz="{origin[0]} {origin[1]} {origin[2]}"/><mass value="{m}"/><inertia ixx="{ix}" ixy="0" ixz="0" iyy="{iy}" iyz="0" izz="{iz}"/></inertial>'

def shape(xyz,size,rgba):
    q=' '.join(str(x) for x in xyz); s=' '.join(str(x) for x in size); col=' '.join(str(x) for x in rgba)
    return f'<visual><origin xyz="{q}"/><geometry><box size="{s}"/></geometry><material name="mat{col.replace(" ","_")}"><color rgba="{col}"/></material></visual><collision><origin xyz="{q}"/><geometry><box size="{s}"/></geometry></collision>'

def native(call,name,xml,xyz,*,fixed=False,k,damping,limit,tag):
    with tempfile.NamedTemporaryFile(prefix='car-native-compliance-',suffix='.urdf',mode='w',delete=False) as f:
        root=ET.fromstring(f'<robot name="{name}">{xml}</robot>'); ET.indent(root); f.write('<?xml version="1.0"?>\n'+ET.tostring(root,encoding='unicode')); path=Path(f.name)
    try:
        b=call("loadURDF",str(path),xyz,useFixedBase=fixed,flags=p.URDF_USE_INERTIA_FROM_FILE)
    finally:path.unlink()
    j=tuple(range(call("getNumJoints",b)))
    assert j
    call("setJointMotorControlArray",b,j,p.VELOCITY_CONTROL,targetVelocities=[0.]*len(j),forces=[0.]*len(j))
    for ix in j:
        call("changeDynamics",b,ix,lateralFriction=1.2,restitution=0,contactStiffness=4000,contactDamping=75)
    call.__self__.compliant[tag]={"body":b,"joints":j,"stiffness":k,"damping":damping,"force_limit":limit}
    return b

def filter_body(call,condition,xyz,tag):
    """A rigid outer frame and seven genuinely spring-supported pleated leaf panels."""
    dark=(.67,.49,.24,1) if condition>=80 else (.31,.22,.14,1)
    side=(.2,.29,.33,1); base=(.045,.06,.075,1)
    # A rigid cartridge core supports the paper on a real shallow spring
    # cavity. The exposed compliant faces have 5mm air clearance beneath
    # before the 4mm compression stop. It avoids loading or grasping the
    # independent delicate leaves as part of the main gripping envelope.
    frame=[((0,0,-.0065),(.060,.054,.033),side),
           ((-.027,0,.0165),(.006,.054,.013),side),((.027,0,.0165),(.006,.054,.013),side),
           ((0,-.024,.0165),(.048,.006,.013),base),((0,.024,.0165),(.048,.006,.013),base)]
    # Distribution of authored rectangular members, each with same assumed
    # effective density. Native inertia about the declared frame center.
    V=[math.prod(dim) for _,dim,_ in frame];M=[.046*v/sum(V) for v in V]
    I=[sum(m*((dim[(i+1)%3]**2+dim[(i+2)%3]**2)/12+xyz[(i+1)%3]**2+xyz[(i+2)%3]**2) for m,(xyz,dim,_) in zip(M,frame)) for i in range(3)]
    xml='<link name="rigid_filter_frame">'+inertia(.046,I[0],iy=I[1],iz=I[2])+''.join(shape(*v) for v in frame)+'</link>'
    for i,y in enumerate((-.018,-.012,-.006,0.,.006,.012,.018)):
        name=f'pleat_{i}'
        xml+=f'<link name="{name}">'+inertia(.002,.0000004,(0,0,-.002))+shape((0,0,-.002),(.046,.0048,.008),dark)+'</link>'
        xml+=f'<joint name="paper_compliance_{i}" type="prismatic"><parent link="rigid_filter_frame"/><child link="{name}"/><origin xyz="0 {y} .021"/><axis xyz="0 0 1"/><limit lower="-.004" upper=".0005" effort="6" velocity=".08"/><dynamics damping=".15" friction=".03"/></joint>'
    b=native(call,"framed_air_filter",xml,xyz,k=60.,damping=.20,limit=.3,tag=tag)
    root=Path(__file__).resolve().parent/"materials"/"visual-polish"
    tex=call("loadTexture",str(root/("filter-paper-clean.png" if condition>=80 else "filter-paper-worn.png")))
    for j in range(7):call("changeVisualShape",b,j,textureUniqueId=tex,rgbaColor=(1.,1.,1.,1.))
    return b

def tire(call,center,side):
    """Mounted rubber tread ring as 16 radial compliant sectors on a fixed hub."""
    orient=p.getQuaternionFromEuler((0,math.pi/2,0))
    # Native fixed hub/rim cylinders plus physical tread sectors.
    rim=(f'<visual><origin rpy="0 {math.pi/2} 0"/><geometry><cylinder radius=".090" length=".10"/></geometry><material name="rim"><color rgba=".68 .79 .81 1"/></material></visual>'
         f'<collision><origin rpy="0 {math.pi/2} 0"/><geometry><cylinder radius=".090" length=".10"/></geometry></collision>')
    xml='<link name="mounted_wheel_hub">'+inertia(.5,.001)+rim+'</link>'
    for i in range(16):
        ang=i*math.tau/16.;r=.132
        name=f'tread_{i}'
        xml+=f'<link name="{name}">'+inertia(.070,.0000155)+shape((0,0,0),(.10,.026,.056),(.064,.076,.078,1))+'</link>'
        xml+=f'<joint name="rubber_compliance_{i}" type="prismatic"><parent link="mounted_wheel_hub"/><child link="{name}"/><origin xyz="0 {r*math.cos(ang)} {r*math.sin(ang)}" rpy="{ang} 0 0"/><axis xyz="0 1 0"/><limit lower="-.006" upper=".0005" effort="30" velocity=".10"/><dynamics damping=".1" friction=".02"/></joint>'
    return native(call,"mounted_radial_tire",xml,center,fixed=True,k=1350.,damping=2.6,limit=16.,tag=f'wheel_{side}')

def step(call,assemblies):
    for item in assemblies.values():
        b,j=item['body'],item['joints']
        states=call("getJointStates",b,j)
        f=[max(-item["force_limit"],min(item["force_limit"],-item["stiffness"]*s[0]-item["damping"]*s[1])) for s in states]
        call("setJointMotorControlArray",b,j,p.TORQUE_CONTROL,forces=f)

def record(call,assemblies):
    return {tag:call("getJointStates",item["body"],item["joints"]) for tag,item in assemblies.items()}

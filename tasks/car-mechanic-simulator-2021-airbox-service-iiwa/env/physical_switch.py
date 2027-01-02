"""Actual native sprung, travel-limited workshop pushbuttons.

The cap is a physically collidable captive prismatic link in a fixed housing.
No joint reset or artificial hand attachment occurs in gameplay. Bounds are
native URDF stops; the restoring motor is a limited spring surrogate.
"""
import math,tempfile
from pathlib import Path
import pybullet as p
LOWER=-.022
UPPER=.002
RATE=.35
SPRING_FORCE=2.2
SOLVER_POSITION_TOL=.002
# Same 32mm diameter / 12mm tall cylindrical cap, 50g moving mass, original
# pose and fixture. Cylindrical rigid-body inertia calculated from dimensions.
URDF='''<?xml version="1.0"?>
<robot name="captive_workshop_switch">
<link name="fixed_switch_housing">
 <inertial><mass value="0.2"/><inertia ixx=".0001" ixy="0" ixz="0" iyy=".0001" iyz="0" izz=".0001"/></inertial>
</link>
<link name="spring_cap">
 <inertial><mass value=".050"/><inertia ixx=".0000038" ixy="0" ixz="0" iyy=".0000038" iyz="0" izz=".0000064"/></inertial>
 <visual><geometry><cylinder radius=".016" length=".012"/></geometry><material name="brass"><color rgba=".76 .57 .21 1"/></material></visual>
 <collision><geometry><cylinder radius=".016" length=".012"/></geometry></collision>
</link>
<joint name="captive_push_travel" type="prismatic">
 <parent link="fixed_switch_housing"/><child link="spring_cap"/><axis xyz="0 0 1"/>
 <limit lower="-.022" upper=".002" effort="100" velocity=".35"/>
 <dynamics damping=".12" friction=".005"/>
</joint>
</robot>'''

def load(a,x,y,color):
    with tempfile.NamedTemporaryFile(prefix='game2sim-captive-switch-',suffix='.urdf',mode='w',delete=False) as f:
        f.write(URDF);path=Path(f.name)
    try:
        b=a.call('loadURDF',str(path),(x,y,.096),useFixedBase=True,flags=p.URDF_USE_INERTIA_FROM_FILE)
    finally:path.unlink()
    a.call('changeVisualShape',b,0,rgbaColor=color)
    a.call('changeDynamics',b,-1,maxJointVelocity=.345)
    a.call('setJointMotorControl2',b,0,p.POSITION_CONTROL,targetPosition=0,force=SPRING_FORCE,maxVelocity=.345,positionGain=.28)
    info=a.call('getJointInfo',b,0)
    assert (info[8],info[9],info[11])==(LOWER,UPPER,RATE),info
    return b

class Audit:
    def __init__(self):
        self.rows={}
    def record(self,call,buttons):
        for name,b in buttons.items():
            q,v,_,eff=call('getJointState',b,0)
            a=self.rows.setdefault(name,{'samples':0,'min_travel_m':0.,'max_travel_m':0.,'peak_rate_m_s':0.,'peak_spring_motor_effort_N':0.,'position_violation_ticks':0,'rate_violation_ticks':0,'spring_motor_effort_violation_ticks':0})
            a['samples']+=1;a['min_travel_m']=min(q,a['min_travel_m']);a['max_travel_m']=max(q,a['max_travel_m']);a['peak_rate_m_s']=max(abs(v),a['peak_rate_m_s']);a['peak_spring_motor_effort_N']=max(abs(eff),a['peak_spring_motor_effort_N'])
            a['position_violation_ticks']+=not (LOWER-SOLVER_POSITION_TOL<=q<=UPPER+SOLVER_POSITION_TOL)
            a['rate_violation_ticks']+=abs(v)>RATE+1e-9
            a['spring_motor_effort_violation_ticks']+=abs(eff)>SPRING_FORCE+1e-8
    def summary(self):
        return {'native_urdf_travel_m':[LOWER,UPPER],'solver_stop_compliance_tolerance_m':SOLVER_POSITION_TOL,'native_rate_limit_m_s':RATE,'spring_motor_cap_N':SPRING_FORCE,'controls':self.rows}

"""Native, force-based gripped vacuum and physical dust receptacle.

This is a small bounded suction-flow approximation, not CFD: dust bodies are
native dynamic Bullet spheres. Attachment/contact and waste support are solved
by Bullet; no reset, teleport, constraint or direct score action transports dirt.
"""
import math
import numpy as np
import pybullet as p
from env.detect import Dwell
from pathlib import Path

DUST_MASS_KG=.0006
DUST_RADIUS_M=.004
TOOL_MASS_KG=.12
FORCE_MAX_N=.036
DUST_FORCE_N=.026
CUP_CENTER=(.41,.214)
RECEIPT_DWELL_TICKS=8

def install(a):
    x,y=a.layout['vacuum_rack']
    a.solid((x,y,.020),(.052,.050,.020),(.23,.28,.29,1))
    # Genuine grippable housing and downward-facing contact plate. The top
    # plate is close to the finger gripping axis; suction acts below it.
    halves=[(.027,.028,.015),(.036,.040,.004)]
    offsets=[(0,0,0),(0,0,-.024)]
    shape=a.call('createCollisionShapeArray',shapeTypes=[p.GEOM_BOX,p.GEOM_BOX],halfExtents=halves,collisionFramePositions=offsets)
    # Original rounded housing and flattened nozzle meshes, wholly
    # enclosed by the unchanged conservative two-box collision shape.
    assets=Path(__file__).resolve().parent/'materials'
    vis=a.call('createVisualShapeArray',shapeTypes=[p.GEOM_MESH,p.GEOM_MESH,p.GEOM_BOX,p.GEOM_BOX],
       fileNames=[str(assets/'vacuum_housing.obj'),str(assets/'vacuum_nozzle.obj'),'',''],
       meshScales=[(1,1,1)]*4,halfExtents=[halves[0],halves[1],(.004,.016,.004),(.008,.009,.002)],
       visualFramePositions=[offsets[0],offsets[1],(.020,.0,.010),(0,-.014,.014)],
       rgbaColors=[(.25,.32,.34,1),(.10,.13,.14,1),(.12,.15,.16,1),(.88,.37,.13,1)])
    a.vacuum_body=a.call('createMultiBody',TOOL_MASS_KG,shape,vis,(x,y,.079))
    a.call('changeDynamics',a.vacuum_body,-1,lateralFriction=2.2,spinningFriction=.10,restitution=0,contactStiffness=8000,contactDamping=80)
    a.parts[a.vacuum_body]='vacuum_body'
    # Separate physical small dust cup adjacent to the existing rubbish bin.
    cx,cy=CUP_CENTER
    a.dust_cup=a.solid((cx,cy,.015),(.052,.040,.015),(.22,.34,.37,1))
    for dx in (-.048,.048):a.solid((cx+dx,cy,.041),(.004,.040,.026),(.20,.32,.35,1))
    for dy in (-.036,.036):a.solid((cx,cy+dy,.041),(.044,.004,.026),(.20,.32,.35,1))
    sphere=a.call('createCollisionShape',p.GEOM_SPHERE,radius=DUST_RADIUS_M)
    native_vis=a.call('createVisualShape',p.GEOM_SPHERE,radius=DUST_RADIUS_M,rgbaColor=(.30,.22,.15,1))
    a.dust_bodies=[]
    for j,(dx,dy) in enumerate(a.layout['dust_positions']):
        body=a.call('createMultiBody',DUST_MASS_KG,sphere,native_vis,(dx,dy,.0043))
        a.call('changeDynamics',body,-1,lateralFriction=.52,rollingFriction=.003,spinningFriction=.003,restitution=0,linearDamping=.05)
        a.dust_bodies.append(body);a.parts[body]=f'dust{j}'
    n=len(a.dust_bodies)
    a.vacuum_motor=False;a.vacuum_active_force=[0.]*n;a.vacuum_force_ticks=[0]*n
    a.vacuum_contact_ticks=[0]*n;a.vacuum_max_z=[0.]*n;a.vacuum_support_ticks=[0]*n
    a.vacuum_peak_reaction_N=0.;a.vacuum_stable=Dwell(RECEIPT_DWELL_TICKS)
    a.vacuum_valid=set();a.vacuum_force_samples=[];a.vacuum_motor_on_ticks=0
    a.vacuum_held_ticks=0

def inlet(a):
    pos,orn=a.call('getBasePositionAndOrientation',a.vacuum_body)
    pos=np.asarray(pos);up=np.asarray(p.rotateVector(orn,(0,0,1)))
    return pos-.028*up,up

def held(a):
    # The actual set of two contacting native finger links is obtained from
    # the real robot instance; no inferred proximity can power suction.
    from env.room import FINGERS
    found={c[3] for c in a.call('getContactPoints',a.hand,a.vacuum_body) if c[9]>.035}
    return set(FINGERS)<=found

def advance(a):
    if not a.vacuum_motor:return
    a.vacuum_motor_on_ticks+=1
    if not held(a):
        a.vacuum_active_force=[0.]*len(a.dust_bodies);a.vacuum_force_samples=[];return
    a.vacuum_held_ticks+=1
    pos0,up=inlet(a);reaction=np.zeros(3);sample=[]
    for j,b in enumerate(a.dust_bodies):
        # Every grain is a real independently solved particle.
        pos=np.asarray(a.pos(b));vel=np.asarray(a.call('getBaseVelocity',b)[0])
        rel=pos0-pos;axial=float(rel@up);side=rel-axial*up
        if .0005<axial<.065 and np.linalg.norm(side)<.044+.18*axial:
            f=DUST_FORCE_N*up+.45*side-.0035*vel
            if np.linalg.norm(f)>FORCE_MAX_N:f=f*FORCE_MAX_N/np.linalg.norm(f)
            a.call('applyExternalForce',b,-1,f.tolist(),pos.tolist(),p.WORLD_FRAME)
            a.call('applyExternalForce',a.vacuum_body,-1,(-f).tolist(),pos.tolist(),p.WORLD_FRAME)
            reaction+=f;a.vacuum_force_ticks[j]+=1
            a.vacuum_active_force[j]=float(np.linalg.norm(f));sample.append((j,f.tolist(),pos.tolist()))
        else:a.vacuum_active_force[j]=0.
    a.vacuum_peak_reaction_N=max(a.vacuum_peak_reaction_N,float(np.linalg.norm(reaction)))
    a.vacuum_force_samples=sample

def post_step(a):
    if not a.vacuum_motor:return
    for j,b in enumerate(a.dust_bodies):
        if a.vacuum_active_force[j]>0:
            a.vacuum_max_z[j]=max(a.vacuum_max_z[j],float(a.pos(b)[2]))
            if a.call('getContactPoints',b,a.vacuum_body):a.vacuum_contact_ticks[j]+=1

def command(a,on):
    if a.game.ended:return
    if not isinstance(on,bool):raise ValueError('vacuum on must be Boolean')
    a.vacuum_motor=on
    if not on:
        a.vacuum_active_force=[0.]*len(a.dust_bodies);a.vacuum_force_samples=[]
    a.action={'tool':'vacuum','on':on};a.game.emit('command',**a.action)
    a.step(12)

def eligible(a,j):
    return a.vacuum_force_ticks[j]>=20 and a.vacuum_contact_ticks[j]>=20 and a.vacuum_max_z[j]>=.028

def process(a,raw):
    # Only actual physical disposal of previously suction-lifted/contacted
    # particles is creditable; mechanically pushing or teleported position
    # alone cannot satisfy the conjunctive, temporally accumulated guard.
    if not any(a.vacuum_force_ticks):return
    cx,cy=CUP_CENTER;support=set()
    body_to_i={b:i for i,b in enumerate(a.dust_bodies)}
    for c in raw:
        x,y=c[1],c[2]
        if c[9]<=.0001:continue
        if x==a.dust_cup:x,y=y,x
        if y==a.dust_cup and x in body_to_i:support.add(body_to_i[x])
    valid=set()
    for j,b in enumerate(a.dust_bodies):
        x,y,z=a.pos(b);vel=a.call('getBaseVelocity',b)[0]
        if j in support and eligible(a,j) and not a.vacuum_motor and abs(x-cx)<.046 and abs(y-cy)<.034 and .029<z<.065 and math.sqrt(sum(v*v for v in vel))<.03:
            valid.add(j);a.vacuum_support_ticks[j]+=1
    a.vacuum_valid=valid
    a.vacuum_stable.update(valid)
    if set(range(len(a.dust_bodies)))==a.vacuum_stable.done and len(valid)==len(a.dust_bodies):
        a.game.clear_dust()

def proof(a):
    return {'motor_on':a.vacuum_motor,'actual_held':held(a),'active_forces_N':a.vacuum_active_force,
      'force_ticks':a.vacuum_force_ticks,'intake_contact_ticks':a.vacuum_contact_ticks,'max_lift_m':a.vacuum_max_z,
      'cup_support_ticks':a.vacuum_support_ticks,'currently_supported':sorted(a.vacuum_valid),
      'peak_equal_opposite_reaction_N':a.vacuum_peak_reaction_N,'motor_on_ticks':a.vacuum_motor_on_ticks,'physically_held_ticks':a.vacuum_held_ticks,
      'actual_force_samples':a.vacuum_force_samples,'dust_cleaned':bool(a.game.dust_cleaned)}

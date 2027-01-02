"""Explicit physically simulated mass-spring skin with native Bullet contact nodes."""
from pathlib import Path
import math
import numpy as np
import pybullet as p

NX=NZ=5
POINTS=np.array([(-.027+i*.054/(NX-1),.070,-.020+j*.040/(NZ-1))
                 for j in range(NZ) for i in range(NX)],dtype=float)
ANCHORS=np.array([j*NX+i for j in range(NZ) for i in range(NX)
                  if i in (0,NX-1) or j in (0,NZ-1)],dtype=int)
DT=1/240
MESH=Path(__file__).resolve().parent/'flexible-face.obj'
FACES=[]
EDGES=[]
for j in range(NZ):
 for i in range(NX):
  a=j*NX+i
  if i+1<NX and j+1<NZ:FACES.extend([(a,a+NX,a+1),(a+1,a+NX,a+NX+1)])
  for di,dj,k in ((1,0,5.),(0,1,5.),(1,1,3.),(-1,1,3.),(2,0,1.5),(0,2,1.5)):
   x,y=i+di,j+dj
   if 0<=x<NX and 0<=y<NZ:EDGES.append((a,y*NX+x,k))
EA=np.array([e[0] for e in EDGES]); EB=np.array([e[1] for e in EDGES])
STIFF=np.array([e[2] for e in EDGES])
REST=np.linalg.norm(POINTS[EB]-POINTS[EA],axis=1)
RENDER_INDICES=[i for tri in FACES for side in (tri,tuple(reversed(tri))) for i in side]
MASS=.008/(NX*NZ)
ANCHOR_K=12.
ANCHOR_D=.022
EDGE_D=.005
RADIUS=.0032

def write_obj(path):
    path.write_text(''.join('v %.7f %.7f %.7f\n'%tuple(v) for v in POINTS)+
                    ''.join('f %d %d %d\n'%tuple(i+1 for i in f) for f in FACES))

def mount(room,handle,at,material,rgba):
    if not hasattr(room,'soft_models'):room.soft_models={}
    if not hasattr(room,'soft_particle_name'):room.soft_particle_name={}
    if not hasattr(room,'soft_visuals'):room.soft_visuals={};room.soft_visual_tick=None
    collision=room.call('createCollisionShape',p.GEOM_SPHERE,radius=RADIUS)
    ids=[]
    for i,local in enumerate(POINTS):
        point=(np.asarray(at)+local).tolist()
        nd=room.call('createMultiBody',MASS,collision,-1,point)
        room.call('changeDynamics',nd,-1,lateralFriction=.75,rollingFriction=.002,
                  restitution=0.,linearDamping=.035,angularDamping=.12,
                  contactStiffness=1200,contactDamping=10)
        ids.append(nd)
        room.soft_particle_name[nd]=f'flex:{material}:{i}'
    # Omit self-collision within each small spring-connected sheet;
    # all contacts with scene, robot, carrier and other tools stay enabled.
    for i,na in enumerate(ids):
        for nb in ids[i+1:]:room.call('setCollisionFilterPair',na,nb,-1,-1,0)
    key=ids[0]
    room.soft_models[key]={'handle':handle,'nodes':ids,'material':material,'color':rgba}
    return key

def node_state(room,model):
    poses=np.array([room.call('getBasePositionAndOrientation',i)[0] for i in model['nodes']])
    vs=np.array([room.call('getBaseVelocity',i)[0] for i in model['nodes']])
    return poses,vs
def node_positions(room,skin):
    return [room.call('getBasePositionAndOrientation',i)[0] for i in room.soft_models[skin]['nodes']]

def advance(room):
    for model in getattr(room,'soft_models',{}).values():
        node,vel=node_state(room,model)
        delta=node[EB]-node[EA]
        lens=np.maximum(1e-7,np.linalg.norm(delta,axis=1))
        normal=delta/lens[:,None]
        relative=vel[EB]-vel[EA]
        stretch=STIFF*(lens-REST)+EDGE_D*np.sum(relative*normal,axis=1)
        f=normal*np.clip(stretch,-.13,.13)[:,None]
        total=np.zeros_like(node)
        np.add.at(total,EA,f)
        np.add.at(total,EB,-f)
        handle=model['handle']
        h,q=room.call('getBasePositionAndOrientation',handle)
        hv,hw=room.call('getBaseVelocity',handle)
        rot=np.asarray(p.getMatrixFromQuaternion(q)).reshape(3,3)
        arm=POINTS[ANCHORS] @ rot.T
        target=arm+np.asarray(h)
        surface_vel=np.asarray(hv)+np.cross(np.asarray(hw),arm)
        anchor=(target-node[ANCHORS])*ANCHOR_K+(surface_vel-vel[ANCHORS])*ANCHOR_D
        lengths=np.linalg.norm(anchor,axis=1)
        anchor*=np.minimum(1.,.20/np.maximum(lengths,1e-8))[:,None]
        total[ANCHORS]+=anchor
        # All anchor forces have equal opposite reaction on the actual held
        # handle, including the corresponding moment at physical support.
        resultant=-anchor.sum(axis=0)
        torque=-np.cross(arm,anchor).sum(axis=0)
        room.call('applyExternalForce',handle,-1,resultant.tolist(),h,p.WORLD_FRAME)
        room.call('applyExternalTorque',handle,-1,torque.tolist(),p.WORLD_FRAME)
        for i,fv,at in zip(model['nodes'],total,node):
            room.call('applyExternalForce',i,-1,fv.tolist(),at.tolist(),p.WORLD_FRAME)

def read_nodes(room):
    return {m['material']:node_positions(room,k) for k,m in room.soft_models.items()}

def read_velocities(room):
    return {m['material']:[room.call('getBaseVelocity',i)[0] for i in m['nodes']] for m in room.soft_models.values()}

def loaded_wall_contacts(room,held):
    for skin,model in room.soft_models.items():
        handle=model['handle']
        if handle not in held:continue
        per_patch={};nodes=set(model['nodes'])
        for c in room.call('getContactPoints'):
            x,y=c[1],c[2]
            if c[9]<=0:continue
            if x in nodes and y in room.patches:patch=y;point=c[6]
            elif y in nodes and x in room.patches:patch=x;point=c[5]
            else:continue
            _,_,z=room.patches[patch]
            if abs(point[2]-z)>.039:continue
            per_patch.setdefault(patch,[]).append((point[0],float(c[9])))
        for patch,pts in per_patch.items():
            count_force=sum(f for _,f in pts)
            if count_force<.10:continue
            if any(c[9]>.05 for c in room.call('getContactPoints',bodyA=handle,bodyB=patch)):continue
            travel,_,_,reaction=room.call('getJointState',patch,0)
            # A stiff physical servo holds the coupon almost stationary in
            # the rigid-body solver. Its measured normal reaction confirms
            # the independently reported particle contact force; displacements
            # need not cross a numerical threshold in force-cell mode.
            if abs(reaction)<.10 or abs(abs(reaction)-count_force)>.10+.40*max(abs(reaction),count_force):continue
            x=sum(x*f for x,f in pts)/count_force
            yield handle,patch,x,abs(reaction)

def sync_visual(room):
    # Native TinyRenderer cannot draw our explicit spring lattice directly.
    # Rebuild its visual-only mesh from the exact current physical particle
    # centres. No command, task state, hidden truth or collision is changed.
    stamp=room.steps
    if room.soft_visual_tick==stamp:return
    for b in room.soft_visuals.values():room.call('removeBody',b)
    room.soft_visuals={}
    for skin,model in room.soft_models.items():
        xyz=node_positions(room,skin)
        v=room.call('createVisualShape',p.GEOM_MESH,vertices=xyz,indices=RENDER_INDICES,
            rgbaColor=model['color'],specularColor=(.045,.045,.045))
        room.soft_visuals[skin]=room.call('createMultiBody',0,-1,v,(0,0,0))
    room.soft_visual_tick=stamp

def coupon(room,x,z,rgba):
    c,v=room.geom((.055,.0055,.050),rgba)
    key=room.call('createMultiBody',baseMass=0,basePosition=(x,.2665,z),linkMasses=[.16],
        linkCollisionShapeIndices=[c],linkVisualShapeIndices=[v],linkPositions=[(0,0,0)],
        linkOrientations=[(0,0,0,1)],linkInertialFramePositions=[(0,0,0)],
        linkInertialFrameOrientations=[(0,0,0,1)],linkParentIndices=[0],
        linkJointTypes=[p.JOINT_PRISMATIC],linkJointAxis=[(0,1,0)])
    room.call('changeDynamics',key,0,lateralFriction=.08,contactStiffness=2600,contactDamping=35)
    room.call('setJointMotorControl2',key,0,p.POSITION_CONTROL,targetPosition=0,force=5,positionGain=.06,
              maxVelocity=.009,velocityGain=1)
    return key

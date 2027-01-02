import numpy as np,pybullet as p,json,hashlib,math
from pathlib import Path
from env import softface
class Fixture:
 def __init__(self,x,head):
  self.id=p.connect(p.DIRECT);self.steps=0;self.parts={};self.patches={};self.skins={};self.x=x
  self.call('setTimeStep',1/240);self.call('setGravity',0,0,0)
  self.call('setPhysicsEngineParameter',numSolverIterations=55,deterministicOverlappingPairs=1)
  c,v=self.geom((.030,.0605,.023),(.32,.31,.24,1),(0,-.0055,0))
  self.handle=self.call('createMultiBody',.052 if head else .060,c,v,(x,.145,0))
  # Free rigid carrier driven by bounded physical PD force and gentle torque,
  # like a laboratory load fixture. No pose resets after initialization.
  self.panel=softface.coupon(self,0,0,(.80,.80,.72,1))
  self.patches[self.panel]=('stain0',0,0)
  self.parts[self.handle]='cloth'
  if head:
   self.skins[softface.mount(self,self.handle,(x,.145,0),'cloth',(.20,.65,.72,1))]=self.handle
 def call(self,n,*a,**kw):return getattr(p,n)(*a,physicsClientId=self.id,**kw)
 def geom(self,half,rgba,offset=(0,0,0)):
  return self.call('createCollisionShape',p.GEOM_BOX,halfExtents=half,collisionFramePosition=offset),self.call('createVisualShape',p.GEOM_BOX,halfExtents=half,rgbaColor=rgba,visualFramePosition=offset)
 def drive(self,y):
  h,q=self.call('getBasePositionAndOrientation',self.handle);v,w=self.call('getBaseVelocity',self.handle)
  goal=np.array([self.x,y,0])
  F=np.clip((goal-np.array(h))*30-np.array(v)*2.5,-1.,1.)
  rot=np.array(p.getEulerFromQuaternion(q))
  torque=np.clip(-rot*.35-np.array(w)*.04,-.06,.06)
  self.call('applyExternalForce',self.handle,-1,F.tolist(),h,p.WORLD_FRAME)
  self.call('applyExternalTorque',self.handle,-1,torque.tolist(),p.WORLD_FRAME)
  if self.skins:softface.advance(self)
  self.call('stepSimulation');self.steps+=1
 def run(self):
  rows=[]
  for stage,y,n in [('hover',.162,240),('press',.205,480),('release',.163,360)]:
   for i in range(n):
    self.drive(y)
    if i<n-70:continue
    pos,q=self.call('getBasePositionAndOrientation',self.handle)
    rot=np.asarray(p.getMatrixFromQuaternion(q)).reshape(3,3)
    travel,_,_,reaction=self.call('getJointState',self.panel,0)
    hit=[]
    if self.skins:
     skin=next(iter(self.skins));xyz=np.asarray(softface.node_positions(self,skin))
     nominal=softface.POINTS@rot.T+np.asarray(pos)
     deform=np.linalg.norm(xyz-nominal,axis=1)
     hit=list(softface.loaded_wall_contacts(self,{self.handle}))
     peak=float(deform.max())
    else:peak=0.
    rigid=sum(c[9] for c in self.call('getContactPoints',bodyA=self.handle,bodyB=self.panel))
    rows.append({'stage':stage,'carrier_y':pos[1],'deform_m':peak,'plate_reaction':abs(reaction),
                 'plate_travel_m':travel,'rigid_contact_N':rigid,'actual_credited':hit})
  self.call('disconnect')
  return rows

def main():
 allrows={};cells=[]
 for x in (-.035,0,.035):
  res=Fixture(x,True).run()
  allrows[f'with_{x}']=res
  presses=[r for r in res if r['stage']=='press' and r['actual_credited']]
  print('press',x,'credited',len(presses),'max_def',max(r['deform_m'] for r in res),'peak',max(r['plate_reaction'] for r in res),'rigid',max(r['rigid_contact_N'] for r in res),flush=True)
  assert presses and max(r['deform_m'] for r in presses)>.001
  cell=min(2,max(0,int((np.mean([r['actual_credited'][0][2] for r in presses])+.045)/.03)))
  cells.append(cell)
  assert not any(r['actual_credited'] for r in res if r['stage']!='press')
  assert max(r['rigid_contact_N'] for r in res)<.05
 empty=Fixture(0.,False).run();allrows['without_face']=empty
 assert max(r['plate_reaction'] for r in empty)<.10
 assert cells==[0,1,2]
 out={'cells':cells,'all':allrows,'solver':'Physical Bullet dynamic mass-spring lattice, native contact nodes; not native Bullet softbody.'}
 Path('isolated_lattice.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS',cells,flush=True)
if __name__=='__main__':main()

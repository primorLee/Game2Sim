"""Numerical IK and actual actuator interpolation for the Kinova Gen3."""
import numpy as np
ARM_HOME=np.array([0,.26179939,np.pi,-2.26892803,0,.95993109,np.pi/2])
HOME_R=np.array([[0,0,1],[1,0,0],[0,1,0]],dtype=float)
def yaw_mat(y):
 c,s=np.cos(y),np.sin(y);return np.array([[c,-s,0],[s,c,0],[0,0,1]])
class NativeControl:
 def setup_native(self):
  m,d=self.model,self.data
  names=["joint_x","joint_y","joint_th"]+[f"joint_{i}" for i in range(1,8)]
  self.native_q=[m.jnt_qposadr[m.joint(n).id] for n in names]
  self.native_v=[m.jnt_dofadr[m.joint(n).id] for n in names]
  self.native_a=[m.actuator(n).id for n in names]
  self.finger_id=m.actuator("fingers_actuator").id
  self.pinch=m.site("pinch_site").id
  self.ik_data=self.mj.MjData(m)
  self.target_base=np.array([*self.layout["base"],0.])
  self.target_arm=ARM_HOME.copy();self.target_finger=0.
  d.qpos[self.native_q]=np.r_[self.target_base,self.target_arm]
  d.ctrl[self.native_a]=np.r_[self.target_base,self.target_arm];d.ctrl[self.finger_id]=0.
  self.arm_goal=np.array([.5767,.0014,.7687])
 def ik(self,target,heading):
  model=self.model;d=self.ik_data
  d.qpos[:]=self.data.qpos
  d.qpos[self.native_q[:3]]=self.target_base
  d.qpos[self.native_q[3:]]=self.target_arm
  R=yaw_mat(heading)@HOME_R
  jacp=np.zeros((3,model.nv));jacr=np.zeros((3,model.nv))
  for _ in range(90):
   self.mj.mj_forward(model,d);pos=d.site_xpos[self.pinch];rot=d.site_xmat[self.pinch].reshape(3,3)
   dp=target-pos;dr=sum(np.cross(rot[:,i],R[:,i]) for i in range(3))*.5
   if np.linalg.norm(dp)<.001 and np.linalg.norm(dr)<.006:return d.qpos[self.native_q[3:]].copy()
   self.mj.mj_jacSite(model,d,jacp,jacr,self.pinch)
   J=np.vstack((jacp[:,self.native_v[3:]],jacr[:,self.native_v[3:]]*.45))
   dx=np.r_[dp,dr*.45]
   delta=J.T@np.linalg.solve(J@J.T+np.eye(6)*.001,dx)
   d.qpos[self.native_q[3:]]+=np.clip(delta,-.23,.23)
   for j,name in enumerate(f"joint_{i}" for i in range(1,8)):
    i=model.joint(name).id
    if model.jnt_limited[i]:d.qpos[self.native_q[3+j]]=np.clip(d.qpos[self.native_q[3+j]],*model.jnt_range[i])
  raise ValueError(f"IK failed: positional error {np.linalg.norm(dp):.4f}, target {target}")
 def actual_base(self):return self.data.qpos[self.native_q[:3]].copy()

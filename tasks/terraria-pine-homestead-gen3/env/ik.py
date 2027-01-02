from functools import lru_cache
import numpy as np
import mujoco as mj
from env.scene import model
HOME = np.array([0,.38,0.,2.,0.,.76,1.57079633])
@lru_cache(None)
def ik(x,y,z):
    m = model()
    d = mj.MjData(m)
    d.qpos[11:18]=HOME
    yaw=-np.arctan2(y,x)
    d.qpos[11]+=yaw
    d.qpos[17]+=yaw
    h=m.body('hand').id
    J=np.zeros((6,m.nv))
    limits=np.where(m.jnt_limited[5:12,None], m.jnt_range[5:12], [-6.28,6.28])
    for _ in range(110):
        mj.mj_fwdPosition(m,d)
        delta=np.zeros(6)
        delta[:3]=[x,y,z+.1114]-d.xpos[h]
        mj.mju_subQuat(delta[3:],np.array([0.,1,0,0]),d.xquat[h])
        delta[3:]=d.xmat[h].reshape(3,3)@delta[3:]
        if np.linalg.norm(delta)<1e-6:
            return d.qpos[11:18].copy()
        mj.mj_jacBody(m,d,J[:3],J[3:],h)
        a=J[:,10:17]
        dq=a.T@np.linalg.solve(a@a.T+.0001*np.eye(6),delta)
        d.qpos[11:18]=np.clip(d.qpos[11:18]+np.clip(dq,-.2,.2),*limits.T)
    raise RuntimeError((x,y,z,delta))



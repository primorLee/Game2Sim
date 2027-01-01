"""Joint references from damped Cartesian IK. Actual motion comes from bounded actuators."""
import numpy as np
import mujoco as mj

from env.layout import X, Z, OFFSET


def solve(m, y, height):
    d = mj.MjData(m)
    d.qpos[1:8] = [0,-.45,0,-2.1,0,1.65,.7854]
    target = np.array([X,y,Z+height])
    jac = np.zeros((6,m.nv))
    for _ in range(45):
        mj.mj_forward(m,d)
        site = d.site('tcp')
        axes = site.xmat.reshape(3,3).T
        error = np.r_[target-site.xpos, .5*np.cross(axes, np.diag([1,-1,-1])).sum(axis=0)]
        if np.linalg.norm(error)<1e-6:
            return d.qpos[1:8].copy()
        mj.mj_jacSite(m,d,jac[:3],jac[3:],site.id)
        j = jac[:,1:8]
        d.qpos[1:8] += j.T @ np.linalg.solve(j@j.T + .001*np.eye(6),error)
    raise RuntimeError("unreachable docking posture")


def poses(m):
    return {name: solve(m,y,z) for name,y,z in [
        ('ready',-OFFSET,.17), ('pick',-OFFSET,.03),
        ('over',OFFSET,.17), ('drop',OFFSET,.035)]}


def segment(start, stop, seconds):
    steps = round(seconds*100)
    for k in range(1,steps+1):
        u = k/steps
        yield start + (stop-start)*(u*u*(3-2*u))

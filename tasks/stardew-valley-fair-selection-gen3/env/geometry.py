"""MuJoCo scene construction shared by the alternate published robot models."""
import mujoco
import numpy as np
from env import layout
from env.arm import load

def make(setup, dt):
    spec = load()
    spec.option.timestep = dt
    spec.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    spec.option.impratio = 10
    spec.visual.global_.offwidth = 2048
    spec.visual.global_.offheight = 2048
    w = spec.worldbody
    def box(parent, name, pos, half, **kw):
        parent.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_BOX, pos=list(pos), size=list(half),
                        solref=[.006,1], friction=[.85,.003,.0001], **kw)
    box(w, "table", (.35,0,-.023), (.59,.60,.023))
    front, back = setup["sources"][0], setup["sources"][-1]
    center = [0.5*(lo+hi) for lo,hi in zip(front,back)]
    box(w, "cutting_board", (*center[:2], center[2]/2), (.16,.197,center[2]/2))
    n, pitch = layout.ROWS, layout.PITCH
    span = pitch*n/2
    for tray,(x,y,z) in enumerate(setup["trays"]):
        box(w, f"bed{tray}", (x,y,z/2), (span+.007,span+.007,z/2))
        for line in range(n+1):
            off=(line-n/2)*pitch
            box(w,f"rim_x{tray}_{line}",(x+off,y,z+.004),(.0028,span+.0028,.004))
            box(w,f"rim_y{tray}_{line}",(x,y+off,z+.004),(span+.0028,.0028,.004))
    for i,(x,y,top) in enumerate(setup["buttons"]):
        w.add_geom(name=f"socket{i}", type=mujoco.mjtGeom.mjGEOM_CYLINDER,
                    pos=[x,y,(top-.026)/2], size=[.037,(top-.026)/2,0])
        body=w.add_body(name=f"switch{i}", pos=[x,y,top-.006], gravcomp=1)
        body.add_joint(name=f"stroke{i}", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0,0,-1],
                       range=[0,.010], stiffness=520, damping=6, solref_limit=[.004,1])
        body.add_geom(name=f"button{i}", type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[.019,.006,0], mass=.035, solref=[.004,1])
    for i,(kind,(x,y,floor)) in enumerate(zip(setup["stock"],setup["sources"])):
        half=layout.HEIGHT/2
        obj=w.add_body(name=f"object{i}", pos=[x,y,floor+half])
        obj.add_freejoint(name=f"object{i}")
        box(obj,f"grip{i}",(0,0,0),(.022,.022,half),mass=float(layout.MASSES[kind]))
    # Player and wrist cameras are attached to the same compiled model used by policies and videos.
    def look_at(eye,target):
        eye=np.asarray(eye,float); target=np.asarray(target,float)
        forward=(target-eye)/np.linalg.norm(target-eye); x=np.cross(forward,[0,0,1]); x/=np.linalg.norm(x)
        return [*x,*np.cross(x,forward)]
    w.add_camera(name="player", pos=[-.30,-.55,.90], xyaxes=look_at([-.30,-.55,.90],[.40,.02,.0]), fovy=50)
    wrist_body=getattr(__import__('env.arm',fromlist=['WRIST_BODY']), 'WRIST_BODY')
    spec.body(wrist_body).add_camera(name="task_wrist", pos=[.09,0,.02], xyaxes=[0,1,0,.894,0,.447], fovy=70)
    return spec.compile()

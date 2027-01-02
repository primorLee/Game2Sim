import numpy as np
import mujoco as mj
from env import workcell as w
from env.rules import NUMBERS

def grip_contact(m,d):
    sides=set()
    for c in d.contact:
        names=[m.geom(c.geom1).name,m.geom(c.geom2).name]
        if any(x.startswith('tool_') for x in names):
            for n in names:
                if n.startswith('right_pad'):sides.add('right')
                if n.startswith('left_pad'):sides.add('left')
    return len(sides)==2 and d.body('nozzle').xpos[2]>NUMBERS['grasp_height'][1]

def spray(m,d,coverage,rule,events,duration=.28,enabled=False):
    """Integrate dwell at physical sample centers in 15-degree half-cone.
    The model is geometric coverage, not a fluid dynamics solver.
    """
    mask=np.array([1,1,0,1,0,0],np.uint8)
    panel=m.geom('back_panel').id
    nozzle=m.body('nozzle').id
    dirt=[i for i in range(m.ngeom) if m.geom(i).name.startswith('dirt_')]
    for _ in range(round(duration/m.opt.timestep)):
        w.step(m,d)
        if not enabled or not grip_contact(m,d):continue
        origin=d.site('jet_origin').xpos.copy()
        axis=d.site('jet_direction').xpos-origin;axis/=np.linalg.norm(axis)
        for i in dirt:
            if coverage[i]>=NUMBERS['dwell'][1]:continue
            point=m.geom_pos[i].copy();point[0]=.89
            vec=point-origin;dist=np.linalg.norm(vec);u=vec/dist
            if not NUMBERS['minimum_range'][1]<dist<NUMBERS['maximum_range'][1] or axis@u<np.cos(np.deg2rad(NUMBERS['half_angle'][1])):continue
            gid=np.array([-1],dtype=np.int32)
            actual=mj.mj_ray(m,d,origin,u,mask,True,nozzle,gid)
            allowed=(gid[0]==panel and abs(actual-dist)<.004)
            if rule and not allowed:continue
            coverage[i]+=m.opt.timestep
            if coverage[i]>=NUMBERS['dwell'][1]:
                m.geom_rgba[i,3]=0
                events.append({'time':round(d.time,3),'type':'cell_clean','cell':m.geom(i).name,'direct':bool(allowed),'held':True})
    return coverage

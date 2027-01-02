"""How far the visible skin of the arm and hand lies outside its contact shapes, in mm. python armgap.py <task folder>"""
import sys; sys.path.insert(0,sys.argv[1])
import mujoco,numpy as np
from env import world as W, layout as L
from env.trial import Task
t=Task(0); m,d=t.sim.model,t.sim.data
b0=W.build; W.build=lambda l,look=False: b0(l,look).replace('<worldbody>','<worldbody><geom name="probe" type="sphere" size="0.0005" pos="0 0 -5"/>',1)
t=Task(0); m,d=t.sim.model,t.sim.data; probe=m.geom("probe").id
root=m.body("chassis").id; rng=np.random.default_rng(0); hit=[g for g in range(m.ngeom) if m.body_rootid[m.geom_bodyid[g]]==root and m.geom_contype[g]]
worst={}
for g in range(m.ngeom):
    b=m.geom_bodyid[g]
    if m.body_rootid[b]!=root or m.geom_contype[g] or m.geom_group[g]>2 or m.geom_type[g]!=7: continue
    k=m.geom_dataid[g]; v=m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k]+m.mesh_vertnum[k]]; v=v[rng.choice(len(v),min(150,len(v)),replace=False)]
    p=d.geom_xpos[g]+v@d.geom_xmat[g].reshape(3,3).T
    near=[h for h in hit if np.linalg.norm(d.geom_xpos[h]-d.geom_xpos[g])<.6]
    for q in p:
        d.geom_xpos[probe]=q
        worst.setdefault(m.body(b).name,[]).append(min(mujoco.mj_geomDistance(m,d,probe,h,1.0,None) for h in near))
for n,x in worst.items(): print(f"{n:38s} median {1000*max(0,np.median(x)):5.1f}  95% {1000*max(0,np.percentile(x,95)):5.1f}  most {1000*max(0,max(x)):5.1f}")

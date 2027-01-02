"""Run in one task folder, pass its win-0.npz path. Outputs tab-separated shape inventory and recording audit."""
from pathlib import Path
import sys, json
sys.path.insert(0,str(Path.cwd()))
import numpy as np
import mujoco as mj
from env.scene import model
from env.parts import parts, stock
from collections import Counter
def dump(m):
    print('index\tgeom\tbody\tvisible\tcontact masks\tshape\tmass kg\tjoint,range,frictionloss\tdimensions')
    for i in range(m.ngeom):
        g=m.geom(i)
        b=m.body(int(g.bodyid[0]))
        mat=int(g.matid[0])
        visible=(m.mat_rgba[mat,3] if mat>=0 else g.rgba[3])>0
        joints=range(int(b.jntadr[0]),int(b.jntadr[0]+b.jntnum[0]))
        flags=[(m.joint(j).name,int(m.jnt_type[j]),m.jnt_range[j].tolist(),float(m.dof_frictionloss[m.jnt_dofadr[j]])) for j in joints]
        print(i,g.name or '-',b.name or b.id,int(visible),f'{g.contype[0]}/{g.conaffinity[0]}',mj.mjtGeom(int(g.type[0])).name,round(float(b.mass[0]),6),flags,g.size.round(5).tolist(),sep='\t')
def audit(path):
    z=np.load(path,allow_pickle=False)
    m=model(False)
    d=mj.MjData(m)
    t=z['time']
    q=z['qpos']
    e=json.loads(str(z['events']))
    print('RESULT',m.ngeom,model(True).ngeom,len(q),len(e),Counter(x['event'] for x in e))
    print('MASS',{k:round(float(m.body(k).mass[0])*1000,2) for k in ['husky','rim0','base0','left0','rear0','roof0','bench','chair','door','table','torch','striker']})
    print('START',[(s,stock(s)['bench'],stock(s)['door']) for s in (0,4,12)])
    indexes=np.array([m.jnt_qposadr[m.body(k).jntadr[0]] for k in parts])
    xyz=q[:,indexes[:,None]+np.arange(3)]
    print('STEPS',np.diff(t).max(),np.linalg.norm(np.diff(xyz,axis=0),axis=2).max(),xyz[:,:,2].min())
    deep=0
    peak=0
    fingers={m.body(x+'_finger').id for x in ['left','right']}
    piece={m.body(k).id:k for k in parts}
    carried=set()
    for i,x in enumerate(q):
        d.qpos[:]=x
        mj.mj_forward(m,d)
        if d.ncon:deep=min(deep,float(d.contact.dist.min()))
        if d.ncon and sys.argv[-1]=='pads':
            hands={}
            for a,b in m.geom_bodyid[d.contact.geom]:
                if b in fingers:a,b=b,a
                if a in fingers and b in piece:hands.setdefault(piece[b],set()).add(a)
            for k,v in hands.items():
                if len(v)==2 and d.body(k).xpos[2] > stock(0)[k][2]+.022:carried.add(k)
        peak=max(peak,-float(d.joint('spark').qpos[0]))
    print('EXTREMA',deep,peak,len(carried))
    print('RESULTS',[(x['t'],x['event'],x.get('travel_mm')) for x in e if x['event'] in ['ignite','push','inspect','built']],sum(bool(x.get('loaded')) for x in e if x['event']=='drive'))
if __name__=='__main__':
    dump(model(True))
    if len(sys.argv)>1:audit(sys.argv[1])
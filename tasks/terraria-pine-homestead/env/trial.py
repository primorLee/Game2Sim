"""Contact-only manipulations. All furniture and lumber start in the clearing."""
from pathlib import Path
import os,json
import numpy as np
import mujoco as mj
from env.scene import model
from env.ik import ik
from env.parts import parts,frame
from env.rules import Game
from env.mobile import wheels
from env.parts import dock
from policies.plans import sequence
DT=.002
LIMIT=490
class Trial:
    def __init__(self,seed=0,off=(),record=False):
        self.g=Game(seed,off)
        m=self.m=model()
        d=self.d=mj.MjData(m)
        self.goal=ik(.41,.018,.247)
        self.grip=210
        d.qpos[11:18]=self.goal
        d.qpos[18:20]=.033
        d.ctrl[:7]=self.goal
        d.ctrl[7]=self.grip
        for k,(x,y,z) in self.g.layout.items():
            d.joint(m.body(k).jntadr[0]).qpos[:3]=[x,y,z+.0001+z*.004]
        self.fingers={m.body(s+'_finger').id for s in ('left','right')}
        self.ids={m.body(k).id:k for k in parts}
        self.ids[0]='site'
        self.body_ids=m.geom_bodyid.tolist()
        self.trigger=m.geom('igniter').id
        self.struck=False
        self.obj={k:d.body(k) for k in parts}
        self.stable={k:0 for k in parts}
        self.slide=False
        self.count=0
        self.rec=[] if record else None
        self.cam=None
        self.cross=False
        self.force=m.actuator_gainprm[:7,0]
        self.goals={k:np.array(p.goal) for k,p in parts.items()}
        mj.mj_forward(m,d)
        self.stop=0.
        self.capture([])
    def capture(self,pairs):
        if self.rec is not None:
            d=self.d
            self.rec.append((d.time,d.qpos.copy(),d.qvel.copy(),d.ctrl.copy(),pairs,len(self.g.installed),len(self.g.events)))
    def read(self,camera=None):
        g=self.g
        out=dict(wood=g.wood,placed=sorted(g.installed),base=self.d.qpos[:7].copy(),light=g.lit,seconds=self.d.time,stock=g.layout)
        if camera is not None:
            from env.light import lights
            if self.cam is None:
                self.view=model(True)
                self.vis=mj.MjData(self.view)
                self.cam=mj.Renderer(self.view,360,640,max_geom=4000)
            self.vis.qpos[:]=self.d.qpos
            self.vis.time=self.d.time
            lights(self.view,self.vis,g.lit)
            mj.mj_forward(self.view,self.vis)
            self.cam.update_scene(self.vis,camera=camera)
            out['rgb']=self.cam.render().copy()
        return out
    def detect(self):
        d,m,g=self.d,self.m,self.g
        self.count+=1
        if d.time>=LIMIT:g.finish(d.time,'timeout')
        saving=self.rec is not None and (self.count%10==0 or len(g.events)!=self.rec[-1][-1])
        if self.count%5!=0:
            if saving:self.capture(d.contact.geom.tolist())
            return
        pairs=d.contact.geom.tolist()
        pads={}
        support=set()
        bodies,ids=self.body_ids,self.ids
        for a,b in pairs:
            u,v=bodies[a],bodies[b]
            if u in self.fingers or v in self.fingers:
                if v in self.fingers:u,v=v,u
                if self.trigger in (a,b) and 'torch' in g.paid and np.linalg.norm(self.obj['torch'].xpos-self.goals['torch'])<.010 and d.joint('spark').qpos[0]<-.0028 and not g.ignited:
                    g.ignited=True
                    g.event(d.time,'ignite',travel_mm=round(float(-1000*d.joint('spark').qpos[0]),3))
                if v in ids:pads.setdefault(ids[v],set()).add(u)
            elif u in ids and v in ids:
                support.add((ids[u],ids[v]))
                support.add((ids[v],ids[u]))
        for k,both in pads.items():
            if k in parts and len(both)==2 and self.obj[k].xpos[2]>g.layout[k][2]+.023:g.lift(d.time,k)
        if 'bench' in pads and ('bench','base1') in support and .422<self.obj['bench'].xpos[0]<.455:self.slide=True
        for k in sorted(g.paid):
            obj=self.obj[k]
            p=parts[k]
            v=obj.cvel
            delta=obj.xpos-self.goals[k]
            ok=k not in pads and abs(delta[2])<.004 and delta[0]**2+delta[1]**2<.010**2 and obj.xmat[8]>.987 and obj.xmat[0]>.989 and v[:3]@v[:3]<.09 and v[3:]@v[3:]<.0009 and all((k,s) in support for s in p.on)
            self.stable[k]=self.stable[k]+1 if ok else 0
            if not ok or self.stable[k]==12:
                if ok and k=='bench' and self.slide and not g.pushed:
                    g.pushed=True;g.event(d.time,'push')
                g.place(d.time,k,ok)

        if saving or self.rec is not None and len(g.events)!=self.rec[-1][-1]:self.capture(pairs)
    def move(self,xy=None,z=None,grip=None,duration=.27):
        m,d=self.m,self.d
        prev=self.goal
        goal=prev if xy is None else ik(xy[0]-d.qpos[0],xy[1],z).copy()
        if xy is not None and self.cross:goal[6]-=np.pi/2
        gap=self.grip if grip is None else grip
        n=round(duration/DT)
        for j in range(n):
            if self.g.terminal:return
            u=(j+1)/n
            f=u*u*(3-2*u)
            d.ctrl[:7]=prev+f*(goal-prev)+d.qfrc_bias[10:17]/self.force
            d.ctrl[7]=self.grip+f*(gap-self.grip)
            wheels(d,self.stop)
            mj.mj_step(m,d)
            self.detect()
        self.goal,self.grip=goal,gap
    def drive(self,target,k,loaded):
        d=self.d
        origin=self.stop
        if target==origin or self.g.terminal:return
        self.g.event(d.time,'drive',item=k,loaded=loaded,target=target)
        n=round(3.2/DT)
        for i in range(n):
            if self.g.terminal:return
            u=(i+1)/n
            self.stop=origin+(target-origin)*u*u*(3-2*u)
            wheels(d,self.stop)
            d.ctrl[:7]=self.goal+d.qfrc_bias[10:17]/self.force
            mj.mj_step(self.m,d)
            self.detect()
        self.move(duration=.62)
        self.g.event(d.time,'dock',item=k,loaded=loaded,base=d.qpos[:3].tolist(),cargo=self.obj[k].xpos.tolist())
    def transfer(self,k):
        g,d=self.g,self.d
        b=parts[k]
        go=self.move
        s=g.layout[k][0],g.layout[k][1]-dock(k)
        z=g.layout[k][2]
        r=b.goal[:2] if k!='bench' else (.455,-.067)
        if k=='door':r=(r[0]-.003,r[1])
        h=b.depth
        self.cross=b.cross
        narrow=k.startswith(('base','roof'))
        spread=147 if narrow else 207 if k.startswith('rear') else 222
        go(s,.259,spread,1.18)
        self.drive(dock(k),k,False)
        go(duration=.17)
        go(s,z+h+.055,duration=.59)
        go(s,z+h,duration=.41)
        go(duration=.27)
        go(grip=0,duration=.20)
        go(duration=.19)
        go(s,.236+h,duration=.86)
        go(duration=.2)
        self.drive(0.,k,True)
        swing = 1.29
        if k == 'bench' and s[0] < .25:
            # Allow more time to settle after clearing the tall door in
            # an adjacent rack slot. A skewed foot can catch the floor seam.
            door_offset = np.subtract(g.layout['door'][:2], s)
            if np.linalg.norm(door_offset) < .15:
                swing = 3.65 if door_offset[1] > 0 else 2.8
            else:
                swing = 2.45
        go(r,.236+h,duration=swing)
        go(duration=.25)
        go(r,b.goal[2]+h+.048,duration=.66)
        go(r,b.goal[2]+h+.003,duration=.44)
        go(duration=.23)
        go(grip=160 if k.startswith(('left','right')) else spread if k!='torch' else 150,duration=.21)
        go(duration=.19)
        go(r,b.goal[2]+h+.055,duration=.38)
        go(r,.268,duration=.57)
    def push(self):
        go=self.move
        self.cross=False
        go((.521,-.067),.25,0,.82)
        go(duration=.19)
        go((.521,-.067),.059,duration=.82)
        go(duration=.2)
        for x in np.linspace(.512,.448,8):go((x,-.067),.059,duration=.13)
        go(duration=.25)
        go((.448,-.067),.26,duration=.74)
    def tool(self,action,k=None):
        self.g.event(self.d.time,'command',tool=action,item=k)
        self.cross=False
        if action=='transfer':self.transfer(k)
        elif action=='push':self.push()
        elif action=='ignite':
            p=parts['torch'].goal[:2]
            self.move(p,.153,0,.52)
            self.move(duration=.14)
            self.move(p,.097,duration=.48)
            self.move(duration=.18)
            self.move(p,.091,duration=.22)
            self.move(duration=.18)
            self.move(p,.104,duration=.24)
            self.move(p,.27,duration=.69)
        elif action=='check':
            self.move((.236,.31),.275,175,1.35)
            self.move(duration=.6)
            self.g.check(self.d.time)
            self.capture(self.d.contact.geom.tolist())
        else:raise ValueError(action)
    def save(self,path):
        time,q,vel,ctrl,contacts,score,ne=zip(*self.rec)
        np.savez_compressed(path,time=time,qpos=q,qvel=vel,ctrl=ctrl,
            contacts=json.dumps(contacts),progress=score,event_count=ne,
            events=json.dumps(self.g.events),start=json.dumps(self.g.start))

def play(plan,seed=0,off=(),record=None,debug=False):
    tr=Trial(seed,off,record is not None)
    g=tr.g
    if plan == 'nothing':
        # Keep the reset arm, hand and wheel targets under feedback. Let the
        # normal physics clock and terminal detector end the idle episode.
        tr.move(duration=LIMIT + DT)
    for cmd in sequence(plan):
        tr.tool(*cmd)
        if debug:
            print(cmd,(tr.d.qpos[:7]*1000).round(2),round(tr.d.time,3),g.events[-1]['event'],len(g.installed),g.wood,[(k,(tr.obj[k].xpos*1000).round(1).tolist()) for k in parts if k not in g.installed and (k in g.paid or np.linalg.norm(tr.obj[k].xpos[:2]-g.layout[k][:2])>.006)],flush=True)
        if g.terminal:break
    if record is not None:tr.save(record)
    return dict(completed=g.terminal=='built',timed_out=g.terminal=='timeout',seconds=tr.d.time,source_score=int(g.terminal=='built'),benchmark_score=len(g.installed),start=g.start,events=g.events,notes=g.terminal)

def run(plan,seed,rules_off=()):
    directory=os.environ.get('PINE_RECORDINGS')
    record=None
    if directory:
        root=Path(directory)
        root.mkdir(parents=True,exist_ok=True)
        tag = {'reuse': 'win', 'extra_table': 'control' if rules_off else 'loss',
               'shortcut': 'shortcut', 'nothing': 'nothing'}.get(plan)
        if tag is None:
            raise ValueError(f'Unknown plan: {plan!r}')
        record=root/f'{tag}-{seed}.npz'
    return play(plan,seed,rules_off,record)

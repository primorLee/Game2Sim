"""Motion primitives drive the actuators. Only the contact detectors score."""
from functools import lru_cache
from pathlib import Path
import json
import numpy as np
import mujoco as mj
from env.scene import XY, TOP, RACK, model, paint
from env.rules import Game
from policies import plans

DT = .002
LIMIT = 45
from env.ik import ik

from env import controls

class Trial:
    def __init__(self,seed,off=(),record=False):
        self.g=Game(seed,off)
        self.m=m=model()
        self.d=d=mj.MjData(m)
        self.goal=ik(.40,0,.216)
        d.qpos[:7]=self.goal
        self.grip=0
        self.held=0
        self.fingers={m.body(f'{side}_finger').id for side in ('left','right')}
        self.keys={m.geom(f'key{i}').id:i for i in range(16)}
        self.tag=m.geom('tag').id
        self.count=np.zeros(16,dtype=int)
        self.latched=set()
        self.candidate=None
        self.stable=0
        self.rec=[] if record else None
        self.cam=None
        mj.mj_forward(m,d)
        self.pushed=self.turned=self.ram_touch=False
        self.handle={m.geom(n).id for n in ('knob','bar')}
        self.ram=m.geom('ram').id if 'ram' in [m.geom(j).name for j in range(m.ngeom)] else -1
        self.capture([])

    def capture(self,pairs):
        d=self.d
        if self.rec is not None:
            self.rec.append((d.time,d.qpos.copy(),d.qvel.copy(),d.ctrl.copy(),pairs,
                             len(self.g.clues)-7,len(self.g.events)))

    def read(self,camera=None):
        status=dict(clues=self.g.clues.copy(),flag=self.g.flag,seconds=self.d.time,
                    presses=self.g.presses,limit=self.g.limit,armed=self.g.armed,feed=self.pushed,left=4-int(self.g.flag is not None))
        if camera:
            if camera not in ('overhead','wrist','panel'):
                raise ValueError(camera)
            if self.cam is None:
                self.cam=mj.Renderer(self.m,360,640,max_geom=2600)
            hit=self.g.events[-1] if self.g.terminal=='trip' else {}
            paint(self.m,self.g.clues,hit.get('cell'),hit.get('mines',()))
            controls.indicators(self.m,self.d,False)
            self.cam.update_scene(self.d,camera=camera)
            status['rgb']=self.cam.render().copy()
        return status

    def detect(self):
        d,m,g=self.d,self.m,self.g
        contacts=d.contact
        pairs=contacts.geom.tolist()
        touched=set()
        gripping=set()
        support=None
        for a,b in pairs:
            if (a in self.handle or b in self.handle) and not self.turned and d.joint('turn').qpos[0]>1.12 and (m.geom_bodyid[a] in self.fingers or m.geom_bodyid[b] in self.fingers):
                self.turned=True
                g.event(d.time,'turn',angle_rad=round(float(d.joint('turn').qpos[0]),4))
            if self.ram in (a,b) and (m.geom_bodyid[a] in self.fingers or m.geom_bodyid[b] in self.fingers):
                self.ram_touch=True
            for first,last in ((a,b),(b,a)):
                other=m.geom_bodyid[last]
                if first==self.tag:
                    if other in self.fingers:
                        gripping.add(other)
                    if last in self.keys:
                        support=self.keys[last]
                if first in self.keys and other in self.fingers:
                    touched.add(self.keys[first])
        if not g.terminal:
            g.armed=self.turned and d.joint('turn').qpos[0]>1.12
            if not self.pushed and d.joint('feed').qpos[0]>.063 and self.ram_touch:
                self.pushed=True
                g.event(d.time,'push',item='tray',travel_m=round(float(d.joint('feed').qpos[0]),4))
            for i in touched-self.latched:
                if d.qpos[9+i]<-.004:
                    self.count[i]+=1
                    if self.count[i]>=6:
                        self.latched.add(i)
                        g.press(i,d.time)
            for i in np.flatnonzero(self.count):
                if i not in touched or d.qpos[9+i]>=-.004:
                    self.count[i]=0
            for i in tuple(self.latched):
                if d.qpos[9+i]>-.0015:
                    self.latched.remove(i)
            z=d.qpos[27]
            if len(gripping)==2 and z>.125 and not self.held:
                self.held=1
                g.event(d.time,'grasp',height_m=round(z,4))
            if support is not None and not gripping and np.linalg.norm(d.joint(int(m.body("marker").jntadr[0])).qvel[:3])<.03:
                if np.linalg.norm(d.qpos[25:27]-XY[support])<.013 and support not in g.clues:
                    self.stable=self.stable+1 if self.candidate==support else 1
                    self.candidate=support
                    if self.stable>=50 and g.flag!=support:
                        g.flag=support
                        g.event(d.time,'place',cell=support)
                else:
                    self.stable=0
            else:
                self.stable=0
                if g.flag is not None and (support!=g.flag or gripping):
                    g.event(d.time,'unmark',cell=g.flag)
                    g.flag=None
            if d.time>=LIMIT and not g.terminal:
                g.terminal='timeout'
                g.event(d.time,'timeout')
        if self.rec is not None and (round(d.time/DT)%10==0 or len(g.events)!=self.rec[-1][-1]):
            self.capture(pairs)

    def move(self,xy=None,z=None,grip=None,duration=.35):
        m,d=self.m,self.d
        prev=self.goal
        goal=prev if xy is None else ik(*xy,z)
        gap=self.grip if grip is None else grip
        n=round(duration/DT)
        for j in range(n):
            if self.g.terminal:
                break
            u=(j+1)/n
            f=u*u*(3-2*u)
            d.ctrl[:7]=prev+f*(goal-prev)+d.qfrc_bias[:7]/m.actuator_gainprm[:7,0]
            d.ctrl[7]=self.grip+f*(gap-self.grip)
            mj.mj_step(m,d)
            self.detect()
        self.goal,self.grip=goal,gap

    def tool(self,kind,i):
        if not isinstance(i,int) or not 0<=i<16:
            raise ValueError(i)
        p=XY[i]
        self.g.event(self.d.time,'command',tool=kind,cell=i)
        go=self.move
        if kind in ('push','turn'):
            getattr(controls,kind)(go,False)
        elif kind=='mark':
            if self.g.flag is not None:
                self.g.event(self.d.time,'rack_empty')
                return
            go(RACK,.196,210,.88)
            go(RACK,.089,duration=.58)
            go(duration=.35)
            go(grip=0,duration=.20)
            go(duration=.28)
            go(RACK,.194,duration=.68)
            go(duration=.28)
            go(p,.194,duration=1.12)
            go(duration=.34)
            # A higher release avoids tipping the marker under the iiwa wrist.
            go(p,.106,duration=.66)
            go(duration=.33)
            go(grip=205,duration=.24)
            go(duration=.24)
            go(p,.192,duration=.62)
            go(grip=0,duration=.3)
        elif kind=='unmark':
            if self.g.flag!=i:
                self.g.event(self.d.time,'no_flag_here',cell=i)
                return
            go(p,.196,210,.88)
            go(p,.089,duration=.58)
            go(duration=.35)
            go(grip=0,duration=.20)
            go(duration=.28)
            go(p,.194,duration=.68)
            go(duration=.28)
            go(RACK,.194,duration=1.12)
            go(duration=.34)
            go(RACK,.092,duration=.66)
            go(duration=.33)
            go(grip=205,duration=.24)
            go(duration=.24)
            go(RACK,.192,duration=.62)
            go(grip=0,duration=.3)
        elif kind=='press':
            go(p,.166,0,.8)
            go(duration=.18)
            go(p,.067,duration=.5)
            go(duration=.25)
            go(p,.168,duration=.52)
        else:
            raise ValueError(kind)

    def save(self,path):
        time,q,vel,ctrl,contacts,score,ne=zip(*self.rec)
        np.savez_compressed(path,time=time,qpos=q,qvel=vel,ctrl=ctrl,
            contacts=json.dumps(contacts),progress=score,event_count=ne,
            events=json.dumps(self.g.events),start=json.dumps(self.g.start))

def play(plan,seed,off=(),record=None):
    tr=Trial(seed,off,record is not None)
    g=tr.g
    try:
        policy=plan if callable(plan) else getattr(plans,plan)
        for act in policy(tr.read):
            tr.tool(*act)
            if g.terminal:
                break
        while not g.terminal:
            tr.move(duration=.25)
        if record is not None:
            tr.save(record)
        return dict(completed=g.terminal=='clear',timed_out=g.terminal=='timeout',
                    seconds=tr.d.time,source_score=int(g.terminal=='clear'),
                    benchmark_score=len(g.clues)-7,start=g.start,events=g.events,notes=g.terminal)
    finally:
        if tr.cam is not None:
            tr.cam.close()

def run(plan,seed,rules_off=()):
    import os
    directory=os.environ.get('PINE_RECORDINGS')
    path=None
    if directory:
        path=Path(directory)
        path.mkdir(exist_ok=True,parents=True)
        tag=('control' if rules_off else dict(update='win',singles='loss',sweep='shortcut').get(plan,plan))
        path=path/f'{tag}-{seed}.npz'
    return play(plan,seed,rules_off,record=path)

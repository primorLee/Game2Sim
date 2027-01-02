"""Isolated actual first-day mechanics pilot; not yet a complete playable round.
Physical entrance toggle and force-driven weighted customer queue. No direct
qpos/qvel writes during play; no score manipulation.
"""
import xml.etree.ElementTree as ET
import math


def add_day_mechanics(xml):
    root=ET.fromstring(xml); world=root.find("worldbody"); actuators=root.find("actuator")
    def geom(parent,name,typ,pos,size,mass=None,rgba="0.3 0.4 0.5 1",**kw):
        values=lambda q:" ".join(map(str,q))
        d=dict(name=name,type=typ,pos=values(pos),size=values(size),rgba=rgba,**kw)
        if mass is not None:d["mass"]=str(mass)
        return ET.SubElement(parent,"geom",**d)
    # Physical storefront glazing with a traversable opening on the customer
    # lane. The cutaway's front is now a real boundary with transparent glass.
    geom(world,"storefront_glazing","box",(.25,-2.57,1.10),(1.90,.018,1.10),rgba=".78 .88 .90 .16")
    geom(world,"storefront_header","box",(0,-2.57,2.24),(2.10,.035,.04),rgba=".28 .34 .34 1")
    geom(world,"storefront_gate_jamb","box",(-1.66,-2.57,1.08),(.025,.045,1.08),rgba=".38 .42 .40 1")
    # Accessible entrance service sign mechanism. Backing is secured to a
    # physical stand, not a floating label.
    geom(world,"day_sign_stand","box",(0,-2.46,.43),(.09,.05,.43),rgba=".23 .26 .25 1")
    geom(world,"day_sign_back","box",(0,-2.410,.95),(.13,.028,.14),rgba=".22 .28 .27 1",solref=".004 1",solimp=".99 .999 .0001")
    # Actual front retaining shoulders stop outward spring rebound. Leave the
    # central finger engagement area open; the two outer edges of the key
    # touch the physical shoulders before it can leave its guide.
    for side in (-1,1):
        geom(world,f"day_sign_front_stop_{side}","box",(side*.068,-2.3239,.945),(.009,.010,.045),rgba=".18 .23 .22 1",solref=".004 1",solimp=".99 .999 .0001")
    b=ET.SubElement(world,"body",name="day_toggle_body",pos="0 -2.35 .945")
    ET.SubElement(b,"joint",name="day_toggle_slide",type="slide",axis="0 -1 0",range="0 .018",limited="true",stiffness="100",damping="3",solreflimit=".004 1",solimplimit=".98 .999 .0001")
    geom(b,"day_toggle_key","box",(0,0,0),(.07,.016,.045),mass=.04,rgba=".22 .73 .35 1")
    # Lightweight physical character representation: each capsule/ellipsoid is
    # part of a 65kg body. Two planar rails have bounded actuated force, and
    # native collision allows blocking/pushing. No animation teleport.
    for i,(x,y,col) in enumerate([(-1.92,-2.84,".26 .42 .60 1"),(-1.92,-3.32,".68 .42 .25 1")]):
        name=f"customer_{i}"
        c=ET.SubElement(world,"body",name=name,pos=f"{x} {y} 0")
        for axis,v in (("x","1 0 0"),("y","0 1 0")):
            ET.SubElement(c,"joint",name=f"{name}_{axis}",type="slide",axis=v,damping="12")
            ET.SubElement(actuators,"position",name=f"{name}_{axis}_cmd",joint=f"{name}_{axis}",kp="150",kv="35",forcelimited="true",forcerange="-160 160")
        geom(c,name+"_torso","capsule",(0,0,.94),(.14,.30),mass=35,rgba=col)
        geom(c,name+"_head","sphere",(0,0,1.43),(.105,),mass=5,rgba=".74 .59 .44 1")
        for side in (-1,1):
            geom(c,f"{name}_leg_{side}","capsule",(side*.072,0,.35),(.062,.27),mass=11,rgba=".19 .22 .25 1")
            geom(c,f"{name}_shoe_{side}","box",(side*.072,0,.071),(.064,.11,.06),mass=1.5,rgba=".08 .09 .11 1",friction=".03 .005 .001")
    return ET.tostring(root,encoding="unicode")


class DayMechanics:
    def __init__(self,m):
        self.m=m; q=m.model
        self.key=q.geom("day_toggle_key").id
        self.dof=q.jnt_qposadr[q.joint("day_toggle_slide").id]
        self.fingers={q.geom(n).id for n in ("finger_left","finger_right")}
        self.count=0; self.open=False;self.debounced=False;self.events=[];self.peak_travel=0.;self.peak_excursion=0.
        self.progress=[0,0];self.initial=[(-1.92,-2.84),(-1.92,-3.32)];self.ready=[False,False]
        self.outprogress=[0,0];self.exit_started=[False,False];self.exited=[False,False];self.skus=[0,5]
        self.routes=[[(-1.92,1.82),(-1.16,2.53)],[(-1.92,1.12),(-1.92,1.82),(-1.16,2.53)]]
        # Exit route returns along another physical lane or follows in order.
        self.exitroutes=[[(-1.92,1.82),(-1.92,-2.10),(-1.92,-2.84),(-.80,-2.84)],
                         [(-1.92,1.82),(-1.92,-2.10),(-1.92,-3.32),(-.80,-3.32)]]
        self.open_time=None
    def step_before(self):
        if not self.open:return
        for i in range(2):
            if self.exited[i]:continue
            name=f"customer_{i}"
            sku=self.skus[i]
            p=self.m.data.body(name).xpos[:2]
            done=sku in self.m.rule.paid or sku in self.m.rule.departed
            if done:
                if not self.exit_started[i]:
                    self.exit_started[i]=True
                    if p[1]<-2.68:self.outprogress[i]=3
                    elif p[1]<-2.10:self.outprogress[i]=2
                    elif p[1]<1.5:self.outprogress[i]=1
                target=self.exitroutes[i][self.outprogress[i]]
                # Explicitly align through the narrow physical jamb, with
                # tighter transverse waypoint tolerance before crossing.
                if abs(p[0]-target[0])<.025 and abs(p[1]-target[1])<.07:
                    if self.outprogress[i]+1==len(self.exitroutes[i]):
                        self.exited[i]=True;self.m.rule.customer_exited.add(sku)
                        self.m.rule.record("customer_exited",sku=sku,native_xy=p.tolist())
                    else:self.outprogress[i]+=1
                    target=self.exitroutes[i][self.outprogress[i]]
            else:
                if self.ready[i]:continue
                target=self.routes[i][self.progress[i]]
                # One cashier queue slot. Let next customer wait outside so a
                # departing customer can traverse the narrow stockroom lane.
                if i==1 and not self.exited[0]:
                    target=(-1.92,-3.32)
                elif math.dist(p,target)<.10:
                    if self.progress[i]+1==len(self.routes[i]):
                        self.ready[i]=True;self.m.rule.customer_ready.add(sku)
                        self.m.rule.record("customer_arrived",sku=sku,native_xy=p.tolist())
                    else:self.progress[i]+=1
                    target=self.routes[i][self.progress[i]]
            # Bounded native position-servo increments from actual body pose,
            # not position writes. Align x before moving through the jamb;
            # avoid a large diagonal impulse that physically jammed a shoe in
            # the measured previous pilot. Relative targets cap speed by the
            # 150N/m spring and damping, while still allowing collision.
            dx=float(target[0]-p[0]);dy=float(target[1]-p[1])
            if abs(p[1]+2.57)<.65 and abs(target[0]+1.92)<.02 and abs(dx)>.025:
                dy=0.
            for k,a in enumerate(("x","y")):
                delta=(dx,dy)[k]
                command=float(p[k])+max(-.28,min(.28,delta))
                self.m.data.ctrl[self.m.model.actuator(f"{name}_{a}_cmd").id]=command-self.initial[i][k]
    def monitor(self):
        m=self.m; travel=float(m.data.qpos[self.dof]); forces=[]
        self.peak_travel=max(self.peak_travel,travel);self.peak_excursion=max(self.peak_excursion,0.,travel-.018,-travel)
        for i,c in enumerate(m.data.contact):
            if self.key in (c.geom1,c.geom2) and self.fingers.intersection((c.geom1,c.geom2)):
                f=m.np.zeros(6);m.mj.mj_contactForce(m.model,m.data,i,f);forces.append(abs(float(f[0])))
        peak=max(forces,default=0.)
        pressed=travel>=.010 and peak>=.35
        self.count=self.count+1 if pressed else 0
        if self.count>=8 and not self.debounced:
            self.debounced=True
            m.rule.record("day_sign_physically_pressed",travel_m=travel,contact_n=peak,dwell_s=self.count*.008)
            if m.rule.toggle_open():
                self.open=not self.open
                self.events.append({"event":"store_opened" if self.open else "store_closed","travel_m":travel,"contact_n":peak,"dwell_s":self.count*.008,"t":m.steps*.008})
        if travel<.002:self.debounced=False

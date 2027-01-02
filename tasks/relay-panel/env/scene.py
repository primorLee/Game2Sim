"""Physical relay panel and contact-preserving visual shells, SI dynamics."""
from pathlib import Path
from functools import lru_cache
from math import sin,cos
import re
import mujoco as mj
import numpy as np
from env.workshop import Lab,mm

P = Path(__file__).resolve().parents[1]/'robot'
XY = [(0.46+(i//4-1.5)*.074,(i%4-1.5)*.074) for i in range(16)]
RACK = (.455,.226)
TOP = .078

def console(lab):
    V,B,C=lab.bevel,lab.box,lab.cyl
    for z,w,h,mat in [(21,174,21,'blackmetal'),(44,171,4,'b27336'),(51,169,3,'alloy')]:
        lab.contact((460,0,z),(w,w,h))
        V((460,0,z),(2*w,2*w,2*h),mat,9, min(2,h*.65))
    lab.sticker((460,0,54.08),333,333,'plate')
    for sx in (-1,1):
        for sy in (-1,1):
            lab.screw(460+sx*158,sy*158,54.3,4.5)
        B((460+sx*173,0,24),(3,321,17),'202830')
        for j in range(18):
            B((460+sx*174,84+j*3.7,24),(2,1.5,12),'0c1419')
    lab.sticker((634.9,0,24),107,27,'nameplate',True)
    lab.contact((450,-252,38),(132,63,38))
    V((450,-252,38),(264,126,76),'blackmetal',8,3)
    V((450,-252,78),(261,123,5),'alloy',7,1)
    lab.sticker((450,-252,80.6),119,256,'meter')
    V((400,-252,82),(117,108,5),'1a2023',4,1)
    lab.sticker((400,-252,84.65),100,104,'dial')
    lab.rod((436,-252,85.3),(369,-231,85.3),.73,'b8301a')
    B((400,-252,88),(115,105,1.2),'glass')
    C((436,-252,86),6,2,'blackmetal')
    C((436,-252,87.2),3,.6,'steel')
    for j in range(3):
        y=-287+35*j
        for z,r,h,c in [(82,12,4,'steel'),(84,10,3,'1a2022'),(86,8,3,['led','e49232','792716'][j])]:
            C((484,y,z),r,h,c)
    for sx in (-1,1):
        for sy in (-1,1): lab.screw(450+124*sx,-252+54*sy,80.7,2)
    for i,(a,b) in enumerate(XY):
        p=(1000*a,1000*b)
        V((*p,54.8),(72,72,1.3),'131b21',5,.35)
        V((*p,57),(69,69,4),'blackmetal',6,1)
        V((*p,59),(65,65,1),'0f1419',4,.35)
        lab.out.append(f'<body name="switch{i}" pos="{a} {b} .069"><joint name="s{i}" type="slide" axis="0 0 1" range="-.009 0" stiffness="920" damping="6" solreflimit=".004 1"/>')
        lab.contact((0,0,0),(31,31,9),f'name="key{i}" mass=".044" solref=".004 1"')
        V((0,0,-.25),(62,62,17.5),'blackmetal',5,2)
        V((0,0,6),(60,60,5.2),'steel',4,1.4)
        V((0,0,7.9),(56,56,2.2),'303d43',3,.85,f'name="face{i}"')
        for k,(a1,b1) in enumerate([(-1,0),(-.5,-1),(.5,-1),(1,0),(.5,1),(-.5,1),(0,0)]):
            size=(3.3,16.8,.35) if b1==0 else (13.5,3.3,.35)
            B((a1*16,-b1*9,9.2),size,'cddfe6',f'name="seg{i}_{k}"')
        for ray in range(4):
            B((0,0,9.47),(32,3.2,.45),'202b33',f'euler="0 0 {ray*np.pi/4}" name="ray{i}_{ray}"')
        C((0,0,9.9),10,.42,'202b33',extra=f'name="mine{i}"')
        lab.out.append('</body>')
    # Rigid flag with a weighted base, rubber grip and raised red pennant.
    lab.out.append('<body name="marker" pos=".385 .226 .101"><freejoint/>')
    lab.contact((0,0,-7),(16,16,16),'name="tag" mass=".043" friction="2 .01 .001" solref=".004 1" condim="4"')
    lab.contact((0,-11,17),(1.4,1.4,9),'name="pole" mass=".0005"')
    lab.contact((0,1,19),(1,11,4),'name="pennant" mass=".0005"')
    V((0,0,-7),(31,31,31.8),'ac281f',3,1.2)
    V((0,0,-20),(32,32,5.9),'blackmetal',3,1)
    for side in (-1,1):
        B((0,side*15.5,-5),(25,1.2,21),'292d32')
        for j in range(-3,4):
            B((0,side*16,j*2.7-5),(24,.2,1.1),'596366')
        B((side*15.6,0,-12),(.5,27,2.7),'f7c65a')
        B((side*15.6,-8,-3),(.55,2,13),'fae1ac')
        for j in range(17):
            B((side*15.6,-6+j,-1),(.55,1,10-j*.55),'ffded0')
    V((0,0,7),(32,32,4),'darkmetal' if 'darkmetal' in lab.assets else 'blackmetal',3,.8)
    C((0,-11,17),1.4,18,'steel')
    C((0,-11,26),2,1.6,'ffbe4c')
    for j in range(24):
        B((0,-10+j,19.6),(2.1,1,11-j*.43),'ed372a')
    lab.out.append('</body>')

def scene():
    xml = (P/'panda.xml').read_text().replace('meshdir="assets"',f'meshdir="{(P/"assets").as_posix()}"')
    xml = re.sub('<keyframe>.*?</keyframe>', '', xml, flags=re.S)
    xml = xml.replace('<body name="left_finger"', '''<camera name="wrist" pos=".105 0 .031" xyaxes="0 -1 0 -.753 0 -.658" fovy="82"/>
        <body name="left_finger"''')
    xml = xml.replace('<option integrator="implicitfast"/>','''<option integrator="implicitfast" cone="elliptic" impratio="8" timestep="0.002"/>
    <visual><global offwidth="1920" offheight="1080"/><quality shadowsize="4096" offsamples="4"/>
    <headlight ambient=".327 .325 .31" diffuse=".078 .08 .082" specular="0 0 0"/>
    <map znear=".00065" zfar="12" shadowscale="1.05"/></visual>''')
    lab=Lab()
    lab.out.append('''<camera name="panel" pos="1.04 -.064 .91" xyaxes=".108 .994 0 -.838 .091 .538" fovy="38"/>
    <camera name="overhead" pos=".46 0 .88" xyaxes="0 1 0 -1 0 0" fovy="34"/>
    <camera name="wide" pos="1.495 -1.19 1.02" xyaxes=".659 .752 0 -.295 .259 .92" fovy="39"/>
    <camera name="detail" pos=".979 .277 .464" xyaxes="-.472 .882 0 -.48 -.257 .839" fovy="36"/>
    <light pos=".64 -.85 1.32" dir="-.28 .69 -1" ambient="0 0 0" diffuse=".28 .285 .29" specular=".16 .17 .18" cutoff="47" exponent="1" attenuation="1 0 0"/>
    <light pos=".94 -.53 1.30" dir="-.48 .43 -1" diffuse=".17 .18 .19" specular=".17 .17 .17" cutoff="49" exponent="1" attenuation="1 0 0"/>
    <light pos="-.275 0 .934" dir=".38 0 -1" diffuse=".26 .22 .165" specular=".34 .30 .19" cutoff="68" attenuation="1 0 0" castshadow="false"/>
    <light pos="1.35 -.32 .85" dir="-1 .15 -.48" diffuse=".23 .225 .214" castshadow="false" cutoff="80" attenuation="1 0 0"/>
    <light pos=".36 1.15 .71" dir="0 -1 -.58" diffuse=".26 .285 .32" specular=".18 .19 .22" castshadow="false" attenuation="1 0 0" cutoff="80"/>''')
    lab.enclosure()
    console(lab)
    from env.controls import switch,tray
    tray(lab)
    switch(lab,False)
    return xml.replace('</asset>',''.join(lab.assets.values())+'</asset>').replace('</worldbody>',''.join(lab.out)+'</worldbody>')

@lru_cache(None)
def model():
    return mj.MjModel.from_xml_string(scene())

def paint(m, clues, hit=None, mines=()):
    digits = ['012345','12','01643','01623','5612']
    for i in range(16):
        shown = i in clues
        m.geom(f'mine{i}').rgba[3]=float(i in mines)
        for j in range(4):m.geom(f'ray{i}_{j}').rgba[3]=float(i in mines)
        c = (.95,.21,.065) if i==hit else (.037,.076,.094) if shown else (.322,.395,.428)
        if i in mines and i!=hit:c=(.50,.18,.15)
        m.geom(f'face{i}').rgba[:3]=c
        for k in range(7):
            rgba=m.geom(f'seg{i}_{k}').rgba
            colors=[(.86,.92,.96),(.37,.81,1),(.36,1,.57),(1,.43,.33),(.86,.62,1)]
            rgba[:]=(*colors[clues.get(i,0)],float(shown and str(k) in digits[clues[i]]))

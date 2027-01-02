"""Timber courses, furniture, mobile base and press ignition. Geometry in mm."""
from pathlib import Path
import re
from functools import lru_cache
import mujoco as mj
import numpy as np
from env.workshop import Lab, mm, vec, rgb
from env.parts import parts,frame,timber
from env.mobile import carrier,platform

P=Path(__file__).resolve().parents[1]/'robot'
def furniture(l,k):
    B,V,C=l.box,l.bevel,l.cyl
    l.out.append(f'<body name="{k}" pos="0 0 .05"><freejoint/>')
    def solid(p,d,m):
        l.contact(p,tuple(x/2 for x in d),f'mass="{m}" friction="2 .01 .001" solref=".004 1" condim="4"')
    if k=='door':

        solid((0,0,4),(40,49,8),.042)
        V((0,0,4),(40,49,8),'493325',2,1)

        solid((0,0,46),(24,46,76),.032)
        V((0,0,46),(24,44,75),'184540',2,1)
        for i in range(-2,3):
            B((12,i*7,44),(2,6.6,69),'28786a' if i%2 else '23695c')
        for s in [-1,1]:
            B((0,20*s,46),(27,6,76),'walnut')
            for z in [20,66]:
                B((13.8,0,z),(2,35,5),'253032')
                C((15,13*s,z),1,1,'brass',True)
        B((0,0,80),(27,46,8),'walnut')
        C((16,10,43),3.2,6,'brass',True)
        B((14,0,55),(1.5,17,11),'brass')
        B((15,0,55),(1.5,14,8),'honey')
    else:
        w,d,h={'bench':(47,70,47),'table':(54,77,57),'chair':(39,40,37)}[k]
        col={'bench':'walnut','table':'oak','chair':'9c4429'}[k]
        solid((0,0,h-10),(d,w,20),.022)
        V((0,0,h-10),(d-1,w,19.8),col,2,1)
        for s in (-1,1):
            for t in (-1,1):
                pos=(s*(d/2-6),t*(w/2-6),(h-20)/2)
                if k=='bench':
                    l.contact(pos,(4.5,4.5,(h-20)/2),'priority="2" mass=".003" friction=".32 .001 .0001" solref=".004 1" condim="4"')
                else: solid(pos,(9,9,h-20),.003)
                V(pos,(9,9,h-20),col,1,.4)
            B((0,s*(w/2-4),h-14),(d,8,10),col)
            B((0,s*(w/2-4),h-5),(d,8,10),'oak' if k!='chair' else 'c76037')
        for i in [-1,0,1]:
            B((0,i*w/3,h-.7),(d,w/3-.5,1.6),'oak' if k!='chair' else 'b95034')
        if k=='chair':
            solid((-17,0,49.5),(6,39,26),.004)
            for j in [-1,0,1]:
                B((-17,j*16,49),(6,6,24),col)
            V((-17,0,58),(6,39,10),'c76037',2,1)
        if k=='chair':
            V((1,0,38),(30,35,3),'d9994f',3,.6)
            for j in [-1,1]:
                B((1,10*j,39.6),(29,1,.3),'91381e')
        if k=='bench':
            B((35,0,34),(2,38,13),'c38449')
            C((37,0,34),2,3,'brass',True)
            B((0,0,10),(56,7,6),col)
            for s in [-1,1]:
                B((s*27,0,10),(6,38,6),col)
            for j in [-1,1]:
                for i in [-1,1]:
                    C((i*29,j*17,47.3),1.4,.5,'brass')
        if k=='table':
            B((0,0,h+.35),(d+1,17,.7),'457d80')
    l.out.append('</body>')

def torch(l):
    l.contact((177,551,63),(24,24,63))
    l.cyl((177,551,63),21,124,'walnut')
    for z in (6,115):l.cyl((177,551,z),23,7,'brass')
    l.cyl((177,551,124),26,4,'oak')
    l.out.append('<body name="torch"><freejoint/>')
    l.contact((0,0,5),(17,17,5),'mass=".031" friction="2 .01 .001" solref=".004 1"')
    l.contact((0,0,32),(13,13,22),'mass=".013" friction="2 .01 .001" solref=".004 1" condim="4"')
    l.bevel((0,0,5),(34,34,10),'413533',2,1)
    l.cyl((0,0,11),16,3,'brass')
    l.cyl((0,0,32),12.8,40,'walnut')
    for z in (17,43,49):l.cyl((0,0,z),14,4,'brass')
    l.out.append('<body name="striker" pos="0 0 .054"><joint type="slide" axis="0 0 1" name="spark" range="-.007 0" stiffness="370" damping="1.6" solreflimit=".004 1"/>')
    l.contact((0,0,5),(10,10,5),'name="igniter" mass=".005" solref=".004 1"')
    l.cyl((0,0,5),11.5,10,'blackmetal')
    l.cyl((0,0,9),10.5,3,'brass')
    l.out.append('</body>')
    for i,(x,y,z,r,h,lean) in enumerate(((0,0,71,9,13,.12),(1,3,81,5,12,-.22),(0,-5,73,4,9,.41),(3,2,88,3,9,.26),(7,0,70,4,9,.1))):
        l.geom((x,y,z),'lantern',f'type="ellipsoid" size="{mm((r,r,h))}" euler="{lean} 0 0" name="flame{i}" ')
    l.out.append('<light name="fire" active="false" pos="0 0 .090" dir="-.8 0 -.42" diffuse="1 .55 .17" attenuation=".62 3 80" cutoff="85" castshadow="false"/></body>')

def materials(l):
    for name,col,emit in [('oak','edb574',0),('walnut','955630',0),('pine','fcd9a6',0),('brass','e4af54',.04),('honey','ffbe60',.67)]:
        tex='texture="plywood"' if name in ('oak','walnut','pine') else ''
        l.assets[name]=f'<material name="{name}" rgba="{rgb(col)} 1" {tex} emission="{emit}" specular=".22" shininess=".4"/>'

def camera(l,name,eye,look,fov):
    n=np.subtract(eye,look)
    n=n/np.linalg.norm(n)
    x=np.cross([0,0,1],n)
    x=x/np.linalg.norm(x)
    l.out.append(f'<camera name="{name}" pos="{vec(eye)}" xyaxes="{vec(x)} {vec(np.cross(n,x))}" fovy="{fov}"/>')

def scene(pretty=True):
    xml=(P/'panda.xml').read_text().replace('meshdir="assets"',f'meshdir="{(P/"assets").as_posix()}"')
    xml=re.sub('<keyframe>.*?</keyframe>', '', xml, flags=re.S)
    xml=xml.replace('<body name="left_finger"', '<camera name="wrist" pos=".105 0 .031" xyaxes="0 -1 0 -.753 0 -.658" fovy="82"/><body name="left_finger"')
    xml=xml.replace('<option integrator="implicitfast"/>','''<option integrator="implicitfast" cone="elliptic" impratio="8" timestep=".002"/>
    <visual><global offwidth="1920" offheight="1080"/><quality shadowsize="2048" offsamples="4"/>
    <headlight ambient=".45 .43 .42" diffuse=".10 .10 .10" specular="0 0 0"/>
    <map znear=".00065" zfar="12" shadowscale="1.05"/></visual>''')
    l=Lab()
    materials(l)
    platform(l,pretty)
    xml=carrier(xml,pretty)
    l.assets['lantern']='<material name="lantern" rgba=".32 .25 .16 1" emission=".01"/>'
    for k in parts:
        if k in frame:timber(l,k,pretty)
        elif k=='torch':torch(l)
        else:furniture(l,k)
    if pretty:
        from env.forest import landscape
        l.out.append('<body name="woods" pos="0 -.55 -.3851">')
        landscape(l)
        l.out.append('</body>')
    camera(l,'forest',(.80,-.45,.27),(.28,-.413,.10),37)
    camera(l,'porch',(1.045,-.065,.279),(.399,0,.10),32)
    camera(l,'lumber',(1.087,.705,.546),(.438,.189,.103),43)
    camera(l,'player',(1.12,-.12,.74),(.401,0,.087),47)
    camera(l,'assembly',(1.07,-.276,.433),(.414,0,.101),40)
    camera(l,'wide',(1.37,-1.04,.93),(.292,0,.241),40)
    camera(l,'detail',(1.016,-.352,.296),(.405,0,.101),34)
    camera(l,'overhead',(.431,0,1.25),(.43,0,.07),51)
    l.out.append("""<light pos=".93 -.73 1.2" dir="-.50 .74 -1" diffuse=".36 .32 .27" specular=".22 .21 .17" cutoff="52" attenuation="1 0 0"/>
    <light pos=".48 .94 .84" dir="0 -1 -.78" diffuse=".32 .38 .46" specular=".18 .19 .22" castshadow="false" attenuation="1 0 0" cutoff="80"/>
    <light pos="-.275 0 .934" dir=".38 0 -1" diffuse=".26 .22 .165" specular=".34 .30 .19" cutoff="68" attenuation="1 0 0" castshadow="false"/>
    <light pos="1.23 .22 .54" dir="-1 -.10 -.48" diffuse=".26 .245 .21" castshadow="false" cutoff="80" attenuation="1 0 0"/>""")
    return xml.replace('</asset>',''.join(l.assets.values())+'</asset>').replace('</worldbody>',''.join(l.out)+'</worldbody>')

@lru_cache(None)
def model(pretty=False):
    return mj.MjModel.from_xml_string(scene(pretty))





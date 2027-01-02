"""Four driven wheels under a free chassis. SI dynamics, mm visual geometry."""
import math
from env.workshop import Lab

R=.1651
TRACK=.555
def carrier(xml,pretty):
    l=Lab()
    l.out.append('<body name="husky"><freejoint name="mobile"/><inertial mass="55" pos="-.25 0 -.177" diaginertia="3.8 2.6 5"/>')
    if pretty:
        B,C=l.box,l.cyl
        def V(pos,dims,color,*_):B(pos,dims,color)
        V((-246,0,-177),(428,742,187),'202a31',14,5)
        V((-246,0,-82),(452,754,39),'eaa327',10,3)
        V((-229,0,-51),(434,677,28),'333f46',8,2)
        V((-94,0,-20),(372,305,40),'acb4b2',7,2)
        for x in (-245,62):
            for y in (-123,123):C((x,y,0),9,6,'3d454c')
        for s in (-1,1):
            B((-246,s*382,-203),(480,36,49),'121b20')
            for x in (-395,-97):
                B((x,s*374,-135),(81,18,38),'73818c')
                B((x,s*384,-135),(64,4,24),'fff4d0' if s==1 else 'ee5638')
            B((-246+s*218,0,-160),(18,357,100),'e9a526')
            for i in range(-4,5):B((-246+s*229,i*29,-157),(6,14,62),'202a31')
    motors=[]
    for i in range(4):
        sign=2*(i%2)-1
        x=-.25+sign*TRACK/2
        y=.256 if i<2 else -.256
        l.out.append(f'<body name="rim{i}" pos="{x} {y} -.22"><joint name="wheel{i}" axis="-1 0 0" damping=".18" armature=".02" limited="false"/><geom name="tire{i}" type="sphere" size="{R}" mass="2.6" friction="1.4 .001 .0001" solref=".004 1" contype="8" conaffinity="8" rgba="0 0 0 0"/>')
        if pretty:
            C((0,0,0),156,106,'20262b',True)
            for j in range(24):
                a=math.pi*j/12
                B((0,158*math.cos(a),158*math.sin(a)),(111,14,28),'343b40',f'euler="{a} 0 0"')
            for j,(r,c) in enumerate(((125,'10171c'),(91,'67727b'),(73,'222b31'),(39,'eeab32'),(22,'43484d'))):
                C((sign*(53+j*2),0,0),r,5,c,True)
            for j in range(6):
                a=math.pi*j/3
                C((sign*60,52*math.cos(a),52*math.sin(a)),7,9,'bec6c7',True)
        l.out.append('</body>')
        motors.append(f'<velocity name="motor{i}" joint="wheel{i}" kv="66" forcerange="-23 23"/>')
    return xml.replace('<worldbody>','<worldbody>'+''.join(l.out)).replace('</worldbody>','</body></worldbody>').replace('</actuator>',''.join(motors)+'</actuator>')

def platform(l,pretty):
    l.out.append('<geom name="lane" type="box" pos="-.25 -.55 -.4351" size=".54 1.79 .05" contype="8" conaffinity="8" rgba="0 0 0 0"/>')
    l.contact((432,-533,-21),(350,1190,21),'name="site"')
    if pretty:
        for y in (-1100,0):
            for i in range(10):
                l.box((117+i*70,y,-21),(69.4,1098,42),'oak' if i%3 else 'pine')
            for x in (117,747):
                for s in [-1,1]:
                    l.box((x,y+485*s,-209),(65,70,350),'walnut')
                    l.cyl((x,y+s*497,.05),5,1,'4b3831')
                    l.box((x,y+485*s,-361),(74,79,48),'313b41')
            l.box((430,y,-62),(670,1086,39),'walnut')
            for x in (93,770):l.box((x,y,.1),(6,1040,.2),'e5b349')
            l.box((-250,y,-386),(902,1098,1.8),'64676a')
            for i in range(5):l.box((-639,y+220*i-440,-384.9),(18,115,.3),'ecce7c')
            for s in [-1,1]:l.box((-177,y+s*47,-384.8),(228,17,.3),'f7eacd')

def wheels(d,stop):
    speed=min(.62,max(-.62,9*(stop-d.qpos[1])))
    turn=-9*d.qpos[6]-.3*d.qvel[5]
    d.ctrl[8:12]=[(speed+turn*s*TRACK/2)/R for s in (-1,1,-1,1)]

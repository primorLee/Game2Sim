"""Flag magazine with a sliding drawer and a mechanical swing gate, in SI units."""
import numpy as np

def switch(l,house=False):
    B,C,V=l.box,l.cyl,l.bevel
    # Pivot beside the delivery pad. The closed gate physically blocks the gripper.
    l.contact((455,317,71),(15,15,71))
    V((455,317,6),(52,52,12),'blackmetal',5,1.5)
    C((455,317,71),15,139,'steel')
    for h in (19,112,134):
        C((455,317,h),18,8,'blackmetal')
        C((455,317,h+4),18,1,'e5994a')
    for dx in (-18,18):
        for dy in (-18,18):l.screw(455+dx,317+dy,12,2.5)
    l.out.append('<body name="gate" pos=".455 .317 .148"><joint name="turn" type="hinge" axis="0 0 1" range="0 1.47" frictionloss=".018" damping=".022" armature=".0002"/>')
    l.contact((0,-45,0),(11,57,6),'name="bar" mass=".063"')
    l.contact((0,-91,14),(10,10,12),'name="knob" mass=".023"')
    V((0,-45,0),(22,114,12),'e0a646',5,1.5)
    V((0,-44,6),(15,62,1),'282d32',3,.4)
    for i in range(5):
        B((0,-19-i*12,6.65),(15,5,.7),'f7b449','euler="0 0 -.5"')
    C((0,0,6),12,6,'blackmetal')
    C((0,0,10),7,2,'steel')
    C((0,-91,15),10,22,'b14e2e')
    C((0,-91,25),11,5,'df7139')
    C((0,-91,28),5,1,'261e16')
    l.out.append('</body>')
    # Visible status indicators at left. The flag on the board is the only chord input.
    V((535,-252,85),(67,95,9),'blackmetal',5,1)
    for j in (0,1):
        y=-271+j*39
        C((535,y,90),14,5,'steel')
        C((535,y,93),10,3,'202f31')
        C((535,y,95),7,2,'944829',extra=f'name="led_mode{j}"')
    for i in (-1,1):
        for j in (-1,1):l.screw(535+i*27,-252+j*40,89,1.6)

def tray(l):
    l.contact((421,226,30),(87,43,30))
    l.bevel((421,226,27),(176,88,54),'blackmetal',6,1)
    for side in (-1,1):
        l.box((421,226+31*side,57),(172,6,6),'steel')
    l.out.append('<body name="shuttle" pos=".385 .226 .069"><joint name="feed" type="slide" axis="1 0 0" range="0 .070" frictionloss=".7" damping="7" solreflimit=".004 1"/>')
    l.contact((0,0,0),(45,37,9),'name="tray" mass=".135" friction="2 .01 .001"')
    l.bevel((0,0,0),(90,74,18),'steel',6,1)
    l.cyl((0,0,9),27,.5,'202d2c')
    l.contact((-39,0,21),(6,21,17),'name="ram" mass=".03"')
    l.bevel((-39,0,21),(12,42,34),'d98936',2,.5)
    for j in range(-2,3):l.box((-45,8*j,24),(1,3,18),'4b3827')
    l.out.append('</body>')

def turn(go,house=False):
    def pt(a):return .455+.091*np.sin(a),.317-.091*np.cos(a)
    go(pt(-.47),.244,0,1.0)
    go(duration=.2)
    go(pt(-.47),.154,duration=.67)
    go(duration=.20)
    for a in np.linspace(-.32,1.25,13):
        go(pt(a),.154,duration=.135)
    go(duration=.22)
    go(pt(1.25),.241,duration=.73)

def push(go,house=False):
    x,y,z,stop=.313,.226,.087,.402
    go((x,y),.245,0,.95)
    go(duration=.19)
    go((x,y),z,duration=.8)
    go(duration=.19)
    for f in np.linspace(.125,1,8):
        go((x+(stop-x)*f,y),z,duration=.137)
    go(duration=.29)
    go((stop,y),.243,duration=.74)

def indicators(m,d,house=False):
    for j,state in enumerate((d.joint('feed').qpos[0]>.063,d.joint('turn').qpos[0]>1.12)):
        m.geom(f'led_mode{j}').rgba[:3]=(.21,.94,.64) if state else (.44,.12,.07)

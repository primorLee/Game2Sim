"""Pilot line for a small batch. Only the machine's internal inventory is schematic."""
import math
import random
from .geometry import Scene, DARK, STEEL, X, Y, Z, pose, rot
from .camera import Camera
from .panda_view import panda, update, frame, keyboard

JADE="1a6b69"
INK="1e292d"
OCHRE="df8a1b"
WHITE="eee8d4"


def workshop(s):
    s.box((.34,0,-.032),(1.4,1.42,.064),(1.33,1.62,1.78),.009,
          tex="hangar_concrete_floor",scale=1.22,metal=.37)
    s.box((.34,-.644,-.28),(1.28,.077,.438),JADE,.008)
    s.box((.34,-.686,-.151),(.66,.012,.046),DARK,.003)
    for i in range(4):
        s.box((.34,-.669,-.184-i*.081),(1.19,.048,.076),JADE,.005)
    s.box((0,0,-.787),(5.7,5.7,.095),(1.60,1.73,1.86),tex="hangar_concrete_floor",scale=2.32)
    s.box((.41,.831,.57),(6,.085,2.78),(.99,1.11,1.21),tex="painted_plaster_wall",scale=1.88)
    s.box((-.581,-.19,.57),(.065,5,3.4),(.9,1.04,1.13),tex="painted_plaster_wall",scale=2.)
    for y in (-.70,.13):
        s.box((-.54,y,.492),(.028,.663,.580),"cbdde1",glow=1.10)
        for t in (-.27,0,.27):
            s.box((-.501,y,.49+t),(.042,.692,.041),DARK,.003)
        for t in (-.336,0,.336):
            s.box((-.498,y+t,.49),(.048,.035,.58),INK)
    for j in range(3):
        y=.645+j*.043
        z=.66-j*.063
        s.pipe([(-.52,y,z),(.42,y,z),(.485,y,z-.062),(.485,y,.12)],.018,
                ("8a9b9c","874626","606e74")[j],metal=.58)
        for x in (-.37,.079,.319):
            s.cyl((x,y,z),.026,.033,DARK,X,metal=.7)
    s.box((.277,.514,.191),(.693,.217,.382),JADE,.019,metal=.28)
    s.box((.277,.391,.213),(.634,.037,.282),INK,.012)
    s.box((.277,.368,.213),(.598,.019,.246),"3d4c4c",.006)
    for x in (.009,.548):
        for z in (.123,.309):s.fastener((x,.356,z),.010,-Y)
    s.tag((.286,.356,.27),.415,.068,"MILL    /    07",INK,"ffc15c",u=X,v=Z)
    s.tag((.277,.356,.143),.394,.043,"2 PLATES    >    1 GEAR",INK,WHITE,u=X,v=Z)
    s.tag((.277,.356,.193),.394,.043,"GEAR + PLATE    >    2 BELTS",INK,WHITE,u=X,v=Z)
    for i in range(12):
        s.box((.051+i*.039,.508,.384),(.016,.126,.008),DARK,.003)
    for x in (.043,.535):
        s.cyl((x,.493,.411),.021,.062,INK)
        s.cyl((x,.493,.456),.019,.046,"feb849",glow=.66)
    s.box((.789,.501,.209),(.232,.193,.418),"525e60",.016,metal=.4)
    for j in range(12):
        s.box((.79,.402,.173+j*.014),(.161,.008,.006),INK,.002)
    s.pipe([(.788,.502,.41),(.788,.502,.599),(.788,.564,.659),(.788,.79,.66)],.041,STEEL,metal=.78)
    for i in range(3):
        s.cyl((.788,.502,.452+i*.067),.048,.012,DARK,metal=.55)
    s.pipe([(.815,.4,.101),(.866,.334,.083),(.887,.273,.025),(.879,.202,.011),(.903,.154,.013),(.931,-.289,.011),(.948,-.328,.011)],
           .009,"ad4b27")
    for x in (-.191,.896):
        s.box((x,-.195,.0009),(.029,.748,.0018),OCHRE)
        for i in range(14):
            s.box((x,-.537+i*.052,.0023),(.027,.019,.001),INK,R=rot(Z,-.48))
    for i in range(9):
        for j in range(3):
            s.fastener((.085+.084*i,-.512+j*.048,.001),.007)
    for i in range(2):
        s.box((.114+i*.046,-.30,.019),(.036,.202,.038),"54666a",.003,metal=.67)
        for j in range(5):
            s.cyl((.114+i*.046,-.371+j*.036,.041),.011,.008,DARK,n=16)
    # Metal collection bins behind the processing counter.
    for y,label in ((-.245,"PLATE"),(-.048,"GEAR"),(.151,"BELT")):
        s.box((.787,y,.0014),(.149,.154,.003),"364144",.001)
        for side in (-1,1):
            s.box((.787+side*.071,y,.018),(.007,.155,.036),STEEL,.002,metal=.77)
            s.box((.787,y+side*.074,.018),(.148,.006,.036),STEEL,.002,metal=.77)
        s.tag((.787,y-.098,.001),.106,.021,label,DARK,WHITE)


def machines(s,w):
    x,y=w.scene["feed"]
    for sign in (-1,1):
        s.box((x+sign*.054,y,.009),(.009,.115,.018),OCHRE,.002)
        s.box((x,y+sign*.054,.009),(.10,.009,.018),OCHRE,.002)
    s.box((x,y,.0005),(.098,.098,.001),INK)
    for j in range(7):
        s.box((x-.039+j*.013,y,.0018),(.006,.086,.0018),"6c7673",metal=.67)
    s.tag((x,y-.078,.001),.116,.025,"FEED",INK,"ffc053")
    for i,(x,y) in enumerate(w.scene["ore"]):
        s.box((x,y,.00015),(.111,.112,.0003),JADE)
        s.box((x,y,.00042),(.103,.104,.0002),"293333")
        s.tag((x,y-.044,.00084),.067,.014,f"ORE  0{i+1}",JADE,WHITE)
    s.tag((.457,-.369,.001),.338,.044,"BATCH  04   /   IRON",INK,"f6c564")
    keyboard(s,w.scene,"gear","GEAR","c07617")
    keyboard(s,w.scene,"belt","BELT","19736a")
    for i in range(4):
        s.group(f"ore_{i}")
        s.box((0,0,-.002),(.046,.042,.051),"71493b",.003,rough=.70)
        for j in (-1,1):
            s.box((0,j*.020,-.006),(.044,.0015,.021),"574540")
            s.box((j*.021,0,-.008),(.003,.041,.036),"835849",.001)
        s.box((0,0,-.020),(.046,.042,.006),"55443b",.001,metal=.59)
        for sign in (-1,1):
            s.box((0,sign*.019,.020),(.045,.004,.006),"a47256",.0008,metal=.46)
            s.box((sign*.021,0,.020),(.003,.042,.006),"a47256",.0008,metal=.46)
        rng=random.Random(333+i)
        for j in range(12):
            x=(j%4-1.5)*.010
            y=(j//4-1)*.011
            s.box((x,y,.021),(.011,.009,rng.uniform(.006,.011)),rng.choice(["734329","8c4c35","6f6766","363131"]),
                  .00035,R=rot(Z,rng.random()*2.5)@rot(X,rng.random()*1.7)@rot(Y,rng.random()))
    for j in range(4):
        s.group(f"plate{j}")
        s.box((0,0,.01+j*.009),(.102,.098,.0083),"aab4b7",.002,metal=.60,rough=.28)
    for j in range(2):
        s.group(f"gear{j}")
        z=.012+j*.020
        s.cyl((0,0,z),.047,.017,"9caaae",Z,36,metal=.72)
        s.cyl((0,0,z+.005),.015,.014,DARK,Z,16)
        for k in range(14):
            a=math.tau*k/14
            s.box((.05*math.cos(a),.05*math.sin(a),z),(.014,.012,.017),"aeb9b9",.001,
                  R=rot(Z,a),metal=.7)
        s.group(f"belt{j}")
        for k in range(8):
            s.cyl(((j-.5)*.058,(k-3.5)*.014,.018),.0066,.051,STEEL,X,16,metal=.80)
        for offset in (-.026,.026):
            s.box(((j-.5)*.058+offset,0,.018),(.005,.124,.025),OCHRE,.001)
    s.group("heat")
    x,y=w.scene["feed"]
    for j in range(6):
        s.box((x-.0325+j*.013,y,.0025),(.006,.082,.0023),"f56823",glow=1.5)


def make(w):
    s=Scene()
    workshop(s)
    machines(s,w)
    panda(s)
    return Camera(s,(.365,0,.197),1.08,(-.82,-.79,1.25),(.54,.21,.61),(.53,.52,.48),1.57)


def picture(w,g,width,height,view):
    if w.camera is None:w.camera=make(w)
    f=update(w)
    for key in g.consumed:f[key]=None
    f["heat"]=pose() if g.pending else None
    for key,count,limit,y in [("plate",g.plates,4,-.245),("gear",g.gears,2,-.048),("belt",g.belts,2,.151)]:
        for i in range(limit):
            f[f"{key}{i}"]=pose((.787,y,0)) if i<count else None
    views={"station":((1.28,-1.39,1.13),(.35,.025,.210),34.5),
           "load":((1.007,-.395,.532),(.492,.089,.071),35),
           "main":((.68,-.969,1.25),(.446,0,.123),37)}
    return frame(w,view,views,width,height)

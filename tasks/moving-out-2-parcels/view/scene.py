"""Dock 04. The pickup row, parcel poses, lift and both fingers follow Bullet."""
import math
import random

from .camera import Camera
from .geometry import DARK, LIGHT, STEEL, Scene, X, Y, Z, body_pose, rot

SAFETY = "f7ad32"
TEAL = "09686a"
INK = "192829"


def carton(s, i):
    kraft = ["b6804d", "cb955e", "ce9e67", "b78958", "c78e57"][i % 5]
    s.box((0,0,0), (.18,.18,.18), (1.34,.94,.61), .0025, tex="painted_plaster_wall",scale=.68)
    for side in (-1,1):
        s.box((side*.045,0,.0896), (.089,.177,.0017), kraft, .0007)
        s.box((0,side*.0901,.060), (.037,.0005,.059), "ad723a", rough=.35)
        s.box((0,side*.0905,.062), (.0009,.0003,.055), "7c4e2d")
        s.box((side*.0865,0,.0906), (.002,.175,.0005), "99673b")
    s.box((0,0,.0909), (.037,.179,.0006), "d8a35f", rough=.29)
    s.box((0,0,.0913), (.0009,.177,.0003), "986432")
    s.box((.044,.023,.091), (.062,.087,.0005), "fff9e6")
    s.tag((.044,.049,.0914), .055,.019, f"D4  0{i+1}")
    for j in range(17):
        w = .0006 if j%3 else .00145
        s.box((.023+j*.0025,.008,.0915), (w,.018,.00025), "222321")
    s.tag((.035,-.0906,-.02),.083,.027,"D O C K   04",u=X,v=Z)
    s.tag((-.0903,0,-.006),.104,.031,"HANDLE WITH CARE",kraft,INK,u=-Y,v=Z)
    for x in (-.068,-.045):
        s.box((x,-.0904,.033),(.003,.0003,.027),INK)
        for k in (-1,1):
            s.box((x+k*.004,-.0904,.042),(.0025,.0004,.014),INK,R=rot(Y,-k*.70))
    s.box((-.056,-.0904,.013),(.041,.0004,.003),INK)


def tug(s):
    s.group("tug")
    s.box((0,0,-.042),(.449,.245,.120),DARK,.018,rough=.39)
    s.box((0,0,.038),(.459,.267,.133),TEAL,.022,rough=.31,metal=.32)
    s.box((-.05,0,.106),(.328,.245,.009), "c5d1d0",.004,metal=.5)
    for x in (-.153,.153):
        for sign in (-1,1):
            y = sign*.115
            s.cyl((x,y,-.069),.070,.047,"161c20",Y,32)
            for r, off, c in [(.052,.023,"48525b"),(.041,.025,"aeb7ba"),(.022,.027,DARK)]:
                s.cyl((x,y+sign*off,-.069),r,.004,c,Y,24,metal=.6)
            for j in range(6):
                a = math.pi*j/3
                s.fastener((x+.031*math.cos(a),y+sign*.029,-.069+.031*math.sin(a)), .0036, sign*Y)
    for j in range(8):
        s.box((-.07+j*.016,-.1336,.049),(.006,.001,.039),INK,.0003)
    s.box((-.226,0,-.017),(.019,.261,.039),SAFETY,.005)
    for side in (-1,1):
        s.box((side*.227,0,.047),(.008,.163,.027),DARK,.003)
        for y in (-.063,.063):
            s.box((side*.232,y,.047),(.004,.031,.013),"bdf5ee",.002,glow=.75)
    s.cyl((-.133,0,.129),.055,.04,INK)
    s.cyl((-.133,0,.154),.049,.018,SAFETY,rough=.24)
    s.cyl((-.133,0,.165),.044,.005,INK)
    for sign in (-1,1):
        y = sign*.054
        s.box((.118,y,.279),(.04,.034,.47),INK,.004,metal=.48)
        s.cyl((.142,y,.296),.007,.422,STEEL,Z,12,metal=.86,rough=.19)
        for z in (.125,.460):
            s.fastener((.118,y+sign*.018,z),.005,sign*Y)
    s.box((.12,0,.51),(.065,.161,.042),TEAL,.004)
    s.cyl((.125,0,.304),.011,.40,"a8b3ad",Z,16,metal=.8)
    s.box((.173,-.09,.543),(.045,.173,.046),DARK,.007)
    s.cyl((.195,-.155,.54),.017,.018,STEEL,X)
    s.cyl((.206,-.155,.54),.013,.005,"133442",X,rough=.09)
    s.tag((-.05,-.134,.084),.165,.029,"MOBILE   /   04",TEAL,"f4fff8",u=X,v=Z)
    s.group("lift")
    s.box((-.207,0,0),(.306,.062,.033),SAFETY,.005,metal=.26)
    s.box((-.31,0,0),(.049,.165,.072),TEAL,.008)
    s.box((-.115,0,0),(.121,.057,.045),"d7d9cf",.004)
    s.box((0,0,0),(.279,.093,.041),TEAL,.006,metal=.25)
    for y in (-.038,.038):
        s.cyl((0,y,-.024),.006,.251,STEEL,X,14,metal=.85)
    for x in (-.117,.117):
        s.fastener((x,0,.0215))
    s.tag((0,0,.0215),.104,.026,"LIFT  02",INK,"efeedc")
    for i in (1,2):
        s.group(i)
        s.box((0,0,0),(.026,.13,.124),"bdc6c7",.003,rough=.31,metal=.7)
        s.box((.012 if i == 1 else -.012,0,0),(.004,.126,.105),DARK,.001)
        for z in (-.034,.033):
            s.fastener((-.013 if i==1 else .013,0,z),.006,-X if i==1 else X)


def dock(s):
    s.box((0,0,-.05),(9,8,.10),(2.24,2.44,2.65),tex="hangar_concrete_floor",scale=3.6)
    for k in range(-3,4):
        s.box((k*1.39+.38,0,.00025),(.005,7,.0004),"474945")
        s.box((0,k*1.55+.23,.00024),(7,.005,.0004),"474945")
    # Flush steel leveller at the mouth of the shutter.
    s.box((1.515,0,.0006),(.65,1.66,.001),(1.56,1.82,1.94),tex="hangar_concrete_floor",scale=1.8,metal=.52)
    for x in (1.18,1.84):
        s.box((x,0,.0018),(.034,1.687,.0014),SAFETY)
    for y in (-.83,.83):
        s.box((1.51,y,.0019),(.66,.035,.001),SAFETY)
    for i in range(17):
        s.box((1.11,-.77+i*.097,.0018),(.090,.045,.001),SAFETY,R=rot(Z,-.52))
    for y in (-.86,.79):
        s.box((-.33,y,.001), (2.60,.027,.001), "e6d8ac")
    for lane in range(5):
        y = -.60+lane*.30
        for side in (-1,1):
            s.box((-1.4,y+side*.135,.001),(.49,.012,.001), "efdfb2")
    s.tag((.35,-1.082,.0012),1.08,.148,"OUTBOUND     /     04","414948","eadfc8")
    for x in (-.55,.20,.79):
        for t in (-1,1):
            s.box((x,t*.055,.0011),(.16,.029,.001),"d1ceba",R=rot(Z,-t*.74))
    # The concrete divider, impact buffer, scuffs and reflective strips.
    s.box((0,.94,.22),(1.24,.24,.44),(1.65,1.8,1.96),.012,tex="hangar_concrete_floor",scale=1.8)
    s.box((0,.94,.429),(1.235,.239,.024),SAFETY,.007)
    s.box((0,.817,.30),(1.2,.008,.122),INK,.002)
    for i in range(10):
        s.box((-.54+i*.12,.812,.30),(.059,.003,.13),SAFETY,R=rot(Y,.47))
    for x in (-.48,.48):
        s.fastener((x,.924,.442),.019)
    # Painted masonry, footing, beams and side loading shutter.
    s.box((0,2.24,1.15),(8,.12,2.3),(1.08,1.17,1.19),tex="painted_plaster_wall",scale=2.5)
    s.box((0,2.175,.30),(8,.012,.60),"33575b")
    s.box((0,2.154,.073),(8,.047,.145),DARK)
    for x in (-2.68,-.94,.99,2.1):
        s.box((x,2.114,1.02),(.09,.12,2.04),"536065",.006,metal=.58)
        s.box((x,2.041,.32),(.15,.051,.64),"d78928",.007)
        for z in (.1,.55):
            s.fastener((x,2.013,z),.012,-Y)
    s.tag((0,2.167,.955),1.12,.246,"DISPATCH    04",INK,"ffc44a",u=X,v=Z)
    for x in (-1.9,1.55):
        s.box((x,2.14,1.01),(.71,.036,.58),"bddbe3",glow=.84)
        for a in (-.35,0,.35):
            s.box((x+a,2.107,1.01),(.027,.046,.63),DARK)
        for z in (.71,1.01,1.31):
            s.box((x,2.107,z),(.74,.046,.027),DARK)
    for z in (.31,.39):
        s.pipe([(-.92,2.128,z),(.94,2.128,z)],.019,"798a8d",metal=.45)
    s.box((2.31,0,1.13),(.12,6,2.4),"4a575c")
    s.box((2.234,0,.907),(.04,1.94,1.815),"d2e0e3",tex="painted_metal_shutter",scale=1.75)
    s.box((2.203,0,.064),(.06,2.0,.126),"2a343a")
    for y in (-1.05,1.05):
        s.box((2.156,y,.913),(.16,.14,1.85),DARK,.017)
        s.box((2.039,y,.24),(.13,.246,.48),SAFETY,.016)
        for z in (.13,.26,.39):
            s.box((1.971,y,z),(.008,.24,.062),INK)
    s.tag((2.202,0,.69),.92,.23,"BAY   04",SAFETY,INK,u=-Y,v=Z)
    for y in (-.72,.72):
        s.cyl((2.116,y,.036),.087,.062,DARK)
        s.cyl((2.116,y,.115),.054,.138,SAFETY)
    # A stacked pallet and shrink-band straps outside the travel envelope.
    for i in range(3):
        x=-2.29+i*.412
        s.box((x,1.803,.057),(.074,.48,.114),"987449")
    for j in range(5):
        s.box((-1.88,1.62+j*.09,.125),(1.036,.076,.028),"c49e6e",.004)
    for j in range(3):
        s.box((-2.2+j*.32,1.80,.314),(.309,.407,.344),"ac8256",.008)
        s.box((-2.2+j*.32,1.80,.491),(.062,.395,.012),"deb97e",.002)
        s.tag((-2.2+j*.32,1.595,.32),.186,.077,f"LOT   {j+223}",u=X,v=Z)
    for x in (-2.12,-1.69):
        s.box((x,1.801,.501),(.024,.441,.006),TEAL)
        s.box((x,1.582,.313),(.024,.008,.379),TEAL)
    rng=random.Random(4)
    for _ in range(52):
        x,y=rng.uniform(-2.55,1.03),rng.uniform(-1.82,.73)
        s.box((x,y,.0007),(.003,rng.uniform(.012,.10),.0002),"505354",R=rot(Z,rng.random()*3))


def make(world):
    s=Scene()
    dock(s)
    tug(s)
    for i,name in enumerate(world.parcels):
        s.group(name)
        carton(s,i)
    return Camera(s, (-.20,.12,.16),3.25,(-.75,-.67,1.4),(1.1,1.4,2.5),(.31,.34,.43),gain=1.56)


def picture(world,width,height,view):
    if getattr(world, "camera", None) is None:
        world.camera=make(world)
    f=world.camera.scene.frame
    b=world.b
    for name,body in world.parcels.items():
        f[name]=body_pose(b,body)
    for link,name in enumerate(["tug","lift",1,2],-1):
        f[name]=body_pose(b,world.robot,link)
    x,y,_=f["tug"][:3,3]
    if view=="overview":
        args=((-1.21,-5.28,4.47),(-.18,.19,.09),31.5)
    elif view=="detail":
        args=((-1.26,-2.08,1.21),(1.15,-.21,.22),31)
    elif view=="pickup":
        args=((-2.54,-2.12,1.21),(-1.53,-.27,.21),35)
    else:
        args=((x+.213,y-.155,.67),(x+.578,y,.108),78)
    return world.camera.render(*args,width,height)

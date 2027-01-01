"""Desk corner, stationery, sliding carton and XYZ stage, in world metres."""
import math
import random

import numpy as np

from env.layout import COLUMNS, DESK_Y, HEIGHTS, SIZES, TRAY_Y
from .camera import Camera
from .geometry import DARK, LIGHT, STEEL, Scene, X, Y, Z, body_pose, pose, rot

BRASS = "b68d51"
OAK = "oak_wood_planks"
GREEN = "275247"
KRAFT = "b88452"
PAPER = "f7eed7"
ACCENT = "cd5533"


def stationery(s, name):
    x, y = SIZES[name]
    h = HEIGHTS[name]
    top = h*.5
    if name == "memo":
        for side in range(9):
            s.box((0,0, -top+(side+.5)*h/9), (x,y,h/9-.00015),
                  ("f6c54e","ffd669","ffd975")[side%3], .00065)
        s.tag((0,.01,top+.00015),.065,.014,"TO DO", "ffdf78","76543e")
        for i in range(3):
            s.box((.004,-.004-.009*i,top+.0003),(.049,.0009,.00028),"be9455")
    elif name == "folio":
        s.box((0,0,0),(x-.004,y-.004,h-.003),PAPER,.001)
        for i in range(11):
            s.box((0,-y*.5+.002,(i-5)*.004), (x-.012,.0005,.0003),"ac9e81")
        for sign in (-1,1):
            s.box((0,0,sign*(top-.0012)),(x,y,.0024),"3e6287",.001)
        s.box((-x*.5+.004,0,0),(.008,y,h),"25486b",.002)
        s.box((x*.19,.001,top+.0008),(.009,y,.0018),DARK,.0005)
        s.box((-.023,.018,top+.0004),(.071,.052,.001),PAPER)
        s.tag((-.023,.024,top+.0011),.064,.018,"ARCHIVE",PAPER,DARK)
        s.box((-.023,.008,top+.0011),(.057,.0013,.0003),STEEL)
        s.box((.046,.059,top+.0011),(.042,.016,.0017),"ddae5c",.0006)
    elif name == "pencil_tin":
        s.box((0,0,-.004),(x,y,h-.008),"27756c",.008,rough=.29,metal=.51)
        s.box((0,0,top-.011),(x,y,.003),STEEL,.001,metal=.8)
        s.box((0,0,top-.005),(x,y,.010),"639b87",.0048,metal=.34,rough=.28)
        s.box((0,0,top), (x-.010,y-.014,.0018),"266c65",.0008,metal=.3)
        for pos in (-.024,-.012,0,.012,.024):
            s.box((pos,-.024,top+.001),(.003,.105,.0018),"5c9c8c",.0008)
        s.tag((0,.051,top+.0015),.061,.021,"PENCILS","e7debd",GREEN)
        s.box((0,-y*.5,top-.01),(.022,.002,.012),STEEL,.001,metal=.85)
    else:
        sketch = name == "sketchbook"
        ink = "a94630" if sketch else "463453"
        s.box((0,0,0),(x-.002,y-.002,h-.005),PAPER,.002)
        for side in (-1,1):
            s.box((0,0,side*(top-.0015)),(x,y,.003),ink,.0014)
        for i in range(6):
            s.box((0,-y*.5+.001, -.012+.004*i), (x-.007,.0005,.0003),"c2ae8b")
        if sketch:
            for j in range(8):
                s.pipe([(-x/2,-.043+j*.012,top-.004),(-x/2,-.043+j*.012,top+.002),
                        (-.049,-.043+j*.012,top+.002),(-.049,-.043+j*.012,top-.002)],.0012,DARK)
            s.tag((.005,.013,top+.00015),.080,.021,"FIELD NOTES",ink,PAPER)
            for k in (-1,1):
                s.box((.005,.013+k*.012,top+.0003),(.078,.001,.0004),BRASS)
        else:
            s.box((-x*.5+.003,0,0),(.006,y,h),ink,.002)
            s.box((.032,0,top+.0006),(.006,y,.0013),"b48c55",.0005)
            s.tag((-.006,.017,top+.0002),.053,.018,"JOURNAL",ink,"ebc885")
            s.box((-.028,-y*.5,0),(.009,.008,.001),"b9903d")


def carton(s):
    s.group("carton")
    s.box((0, TRAY_Y, .0004),(1.9,.348,.0008),"bf905e",tex="painted_plaster_wall",scale=1.07)
    for x in (-.88, 0, .88):
        s.box((x, TRAY_Y, .00088),(.004,.344,.0004),"77502d")
    for side in (-1,1):
        s.box((0,TRAY_Y+side*.186,.06),(1.94,.024,.12),KRAFT,.003)
        s.box((side*.964,TRAY_Y,.06),(.024,.376,.12),KRAFT,.002)
        s.box((0,TRAY_Y+side*.186,.119),(1.931,.018,.003),"dab179",.001)
        for x in (-.87,-.28,.28,.87):
            s.box((x,TRAY_Y+side*.198,.06),(.075,.0015,.119),"c89c60",rough=.39)
        s.box((side*.964,TRAY_Y,.119),(.012,.371,.003),"dfb47a")
    for y in (-.06,-.889):
        s.box((0,y,.128),(1.92,.022,.018),"824f2a",.003)
    s.tag((0,TRAY_Y-.199,.058),.265,.056,"STUDY    /    02",PAPER,DARK,u=X,v=Z)
    s.group("cover")
    s.box((0,0,0),(1.956,.396,.012),(1.12,.82,.54),.003,tex="painted_plaster_wall",scale=1.23)
    s.box((0,.060,.039),(.29,.026,.066),"765032",.005)
    s.box((0,.06,.068),(.287,.027,.008),"d5a864",.002)
    s.tag((0,.047,.042),.18,.039,"SLIDE OPEN", "62412a",PAPER,u=X,v=Z)
    for x in (-.81,.81):
        s.box((x,0,.0066),(.061,.394,.001),"d2a667",rough=.3)
        for sign in (-1,1):
            s.box((x+sign*.03,0,.007),(.001,.392,.0005),"9c713c")
    s.box((0,0,.0063),(1.94,.002,.0004),"74432b")
    s.tag((-.575,.042,.0067),.274,.074,"02   /   OFFICE",PAPER,"563e28")
    s.tag((.526,-.076,.0067),.26,.063,"HANDLE WITH CARE",KRAFT,"53351e")
    for t in (-1,1):
        s.box((t*.019,-.113,.007),(.009,.063,.0015),"4d3b2d",R=rot(Z,-t*.65))
    s.box((0,-.069,.007),(.009,.095,.0015),"4d3b2d")


def robot(s):
    gunmetal = "465458"
    s.group("stand")
    for side in (-1,1):
        x = side*1.04
        for y in (-.695,.711):
            s.box((x,y,.012),(.136,.127,.024),DARK,.008)
            s.box((x,y,.266),(.059,.055,.505),STEEL,.005,metal=.73)
            s.box((x,y-.028,.28),(.013,.002,.49),gunmetal)
            for dx in (-.047,.047):
                s.fastener((x+dx,y,.025),.009)
        s.box((x,0,.507),(.064,1.46,.064),gunmetal,.006,metal=.62)
        s.cyl((x,0,.539),.010,1.398,STEEL,Y,16,metal=.82)
        s.box((x,-.756,.505),(.076,.081,.079),DARK,.008)
        s.box((x,-.79,.505),(.072,.018,.075),ACCENT,.004)
    s.group("bridge")
    # The rail follows Y. A short cantilever leaves the contact patch visible.
    s.box((0,.108,.553),(2.087,.048,.076),LIGHT,.005,metal=.52)
    s.box((0,.081,.553),(2.061,.006,.022),gunmetal,metal=.65)
    s.cyl((0,.067,.548),.009,2.084,STEEL,X,16,metal=.8)
    for x in (-1.04,1.04):
        s.box((x,.108,.55),(.092,.154,.102),gunmetal,.01,metal=.26)
        s.box((x,.108,.596),(.094,.161,.021),ACCENT,.005)
        for y in (.061,.149):
            s.fastener((x,y,.609), .0085)
    s.group("head")
    s.box((0,.033,.56),(.121,.117,.134),DARK,.008)
    s.box((0,.036,.619),(.124,.124,.036),ACCENT,.007)
    s.tag((0,.036,.638),.096,.026,"AXIS Z",ACCENT,"fff1d8")
    for x in (-.04,.04):
        s.cyl((x,-.005,.493),.008,.076,STEEL)
    s.group("palm")
    s.box((0,0,.212),(.047,.04,.425),"889497",.003,metal=.68)
    s.box((0,-.022,.213),(.011,.005,.421),DARK,.002)
    s.box((0,0,0),(.272,.044,.028),gunmetal,.005,metal=.45)
    s.box((0,0,.021),(.148,.055,.034),LIGHT,.004)
    s.box((0,-.027,.018),(.098,.005,.027),ACCENT,.002)
    for x in (-.099,.099):
        s.fastener((x,0,.015))
    s.pipe([(0,0,.082),(.061,-.079,.096),(.075,-.145,.099)],.005,DARK)
    s.box((.075,-.159,.103),(.043,.046,.034),DARK,.006)
    s.cyl((.074,-.147,.089),.014,.016,"364e5c",(0,.5,-1),rough=.17)
    for j in (3,4):
        s.group(j)
        s.box((0,0,0),(.022,.062,.092),STEEL,.004,metal=.65)
        s.box((.010 if j==3 else -.010,0,-.017),(.004,.060,.055),DARK,.0016)
        s.box((0,0,.055),(.022,.032,.026),gunmetal,.003)
        s.box((0,-.031,.015),(.018,.003,.04),ACCENT,.001)


def room(s,world):
    s.box((0,0,-.032),(2.70,1.88,.064),(1.02,1.08,1.12),.012,tex=OAK,scale=2.84)
    s.box((0,1.074,.22),(14,.121,3.7),(1.13,1.17,1.09),tex="painted_plaster_wall",scale=1.88)
    s.box((0,0,-.86),(16,14,.105),"805738",tex=OAK,scale=4)
    for side in (-1,1):
        for y in (-.773,.757):
            s.box((side*1.203,y,-.43),(.097,.090,.77),"563b2e",.009)
    # Window, mullions, sill, pinboard and a desk lamp.
    s.box((-.701,1.001,.726),(1.39,.024,1.1),"c3e0f1",glow=1.43)
    for x in (-1.39,-.715,-.010):
        s.box((x,.967,.697),(.043,.058,1.11),PAPER,.004)
    for z in (.175,.717,1.24):
        s.box((-.696,.96,z),(1.433,.055,.043),PAPER,.004)
    s.box((-.715,.943,.136),(1.54,.161,.052),"eddfbf",.004)
    for i in range(4):
        s.box((-.693,.896,.99+i*.057),(1.384,.062,.007),PAPER,.002,R=rot(X,.65))
    s.box((.679,.979,.613),(1.025,.052,.667),"876445",.016)
    s.box((.679,.949,.613),(.965,.015,.603),"d3ab7c",.006)
    for j,c in enumerate(("fff9e4","f5cb75","e6ecda","c2d8dc")):
        x=.349+j*.211
        z=.70-j%2*.126
        s.box((x,.934,z),(.164,.003,.193),c,R=rot(Y,.064*(-1)**j))
        s.cyl((x,.931,z+.072),.008,.012,ACCENT,Y)
        for k in range(3):
            s.box((x-.018,.931,z+.029-k*.024),(.088-k*.009,.001,.003),"92795d")
    p=(-1.196,.56)
    s.cyl((*p,.021),.127,.042,GREEN)
    s.cyl((*p,.046),.07,.013,BRASS)
    s.pipe([(*p,.05),(-1.171,.61,.531),(-.86,.504,.787)],.016,BRASS,metal=.77)
    s.cyl((-.86,.504,.72),.079,.135,GREEN)
    s.cyl((-.86,.504,.657),.117,.041,GREEN)
    s.cyl((-.86,.504,.635),.108,.007,"ffe3a4",glow=3)
    rng=random.Random(17)
    for i in range(11):
        x=.32+i*.058
        h=rng.uniform(.17,.28)
        c=rng.choice([GREEN,"7f3934","efc980","334a55","9d7446",PAPER])
        s.box((x,.811,h*.5),(.052,.145,h),c,.003)
        for z in (.024,.046,h-.033):
            s.box((x,.737,z),(.046,.002,.004),BRASS)
    s.cyl((1.207,.345,.062),.076,.124,"bb7451")
    s.cyl((1.207,.345,.123),.082,.024,"cf8e62")
    s.cyl((1.207,.345,.136),.075,.002,"432e20")
    for j in range(19):
        a=2.4*j
        d=np.array([math.sin(a),math.cos(a),0])
        p=np.array([1.207,.345,.137])
        top=p+d*rng.uniform(.043,.116)+Z*rng.uniform(.08,.214)
        s.pipe([p,top],.002,"465b34")
        s.box(top,(.054,.012,.117),rng.choice(["365642","5f8348","446239"]),.005,
              R=rot(Z,-a)@rot(X,-.72))
    for j in range(3):
        s.cyl((-.49,.636+j*.016,.007),.0065,.169,("ab4334","cc9234",GREEN)[j],X,6)
        s.cyl((-.402,.636+j*.016,.007),.0065,.017,BRASS,X,8)
    for i in range(3):
        s.box((-.722,.676,.003+i*.006),(.224,.165,.006),PAPER,.001,R=rot(Z,.067*i))
    s.cyl((1.202,-.372,.059),.068,.118,"eae1cc")
    s.cyl((1.202,-.372,.119),.061,.002,"49291d")
    s.pipe([(1.26,-.372,.034),(1.308,-.372,.04),(1.308,-.372,.09),(1.26,-.372,.093)],.009,PAPER)
    s.box((0,DESK_Y,.0004),(1.924,.41,.0008),"244d4b")
    for side in (-1,1):
        s.box((0,DESK_Y+side*.196,.0012),(1.907,.002,.0007),"a6966d")
    for x,(width,depth) in zip(COLUMNS,world.scene["pads"]):
        s.box((x,DESK_Y,.0015),(width,depth,.001),"f4dc9c")
        s.box((x,DESK_Y,.0021),(width-.009,depth-.009,.0005),"426a61")


def make(world):
    s=Scene()
    room(s,world)
    carton(s)
    robot(s)
    for name in world.items:
        s.group(name)
        stationery(s,name)
    return Camera(s,(0,0,.24),1.83,(-.88,.31,1.44),(-.86,.5,.62),(1.00,.72,.35),1.30)


def picture(w,width,height,view):
    if getattr(w,"camera",None) is None:
        w.camera=make(w)
    b=w.b
    f=w.camera.scene.frame
    for name,body in w.items.items():
        f[name]=body_pose(b,body)
    f["cover"]=body_pose(b,w.lid,0)
    for j,name in ((2,"palm"),(3,3),(4,4)):
        f[name]=body_pose(b,w.robot,j)
    x,y,z=f["palm"][:3,3]
    f["bridge"]=pose((0,y,0))
    f["head"]=pose((x,y,0))
    if view=="wrist":
        args=((x+.075,y-.153,z+.080),(x,y,z-.096),78)
    elif view=="items":
        args=((-.15,-1.01,1.57),(.0,-.249,.07),33)
    elif view=="open":
        args=((-.96,-2.48,1.85),(-.065,-.048,.174),36.5)
    elif view=="room":
        args=((.32,-3.01,2.54),(0,.012,.147),29)
    else:
        args=((0,-1.54,2.90),(0,-.032,.104),28)
    return w.camera.render(*args,width,height)

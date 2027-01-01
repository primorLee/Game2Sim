"""An original electronics service bench. Chips and key caps follow Bullet joints."""
from .geometry import Scene, DARK, LIGHT, STEEL, X, Y, Z, body_pose, pose, rot
from .camera import Camera
from .panda_view import panda, update, frame, keyboard

INK="19242e"
COPPER="b48848"
AQUA="58e0ce"
PCB="285d50"
TEXT="e0e8e5"


def module(s, name, capacity, rate):
    s.group(name)
    shade="9d442b" if name=="faulty" else "20624b"
    s.box((0,0,0),(.132,.022,.070),shade,.0018)
    for sign in (-1,1):
        for j in range(8):
            x=(j-3.5)*.015
            s.box((x,.011*sign,.0001),(.012,.002,.022),"1d2427",.0005)
            for k in (-1,1):
                s.box((x,.0114*sign,k*.011),(.009,.0006,.00055),STEEL)
        for j in range(40):
            if j==16:continue
            s.box(((j-19.5)*.00306,.0111*sign,-.030),(.00165,.0009,.0083),"e7b963",metal=.7)
    s.box((0,0,.023),(.131,.024,.023),shade,.001)
    for x in (-.059,.059):
        s.box((x,0,.033),(.011,.023,.003),DARK,.001)
    word="FAILED" if name=="faulty" else f"{capacity} GB  {rate}"
    s.tag((0,0,.03525),.107,.021,word,("f2ccb9" if name=="faulty" else "f0f8e8"),INK)
    s.tag((0,-.01215,.023),.093,.016,word,shade,"fffff8",u=X,v=Z)
    s.tag((0,.01215,.023),.093,.016,word,shade,"fffff8",u=-X,v=Z)


def workbench(s,scene):
    s.box((.34,0,-.032),(1.4,1.42,.064),(1.04,1.06,1.18),.006,tex="oak_wood_planks",scale=1.63)
    s.box((.438,-.017,.0001),(.638,.721,.0002),"295461")
    for i in range(13):
        x=.163+i*.047
        s.box((x,-.328,.00035),(.0005,.084,.0002),"63959a")
    for j in range(4):
        s.box((.438,-.289-j*.024,.00035),(.564,.0006,.0002),"63959a")
    s.tag((.26,-.327,.0006),.169,.029,"ESD   /   SERVICE","295461","96b5ae")
    s.box((.4,.817,.54),(4,.065,2.74),(1.1,1.17,1.21),tex="painted_plaster_wall",scale=1.90)
    s.box((-.46,-.32,.37),(.056,3.04,2.89),(1.11,1.12,1.05),tex="painted_plaster_wall",scale=1.8)
    s.box((0,0,-.80),(5,5,.1),(.82,.8,.83),tex="oak_wood_planks",scale=2.8)
    # Oscilloscope and a laminated order card at the back of the bench.
    s.box((.489,.510,.047),(.272,.146,.094),"4a535b",.008)
    for i in range(9):
        s.box((.5+i*.011,.435,.048),(.005,.003,.054),DARK)
    s.box((.48,.534,.199),(.351,.038,.228),INK,.007)
    s.box((.48,.512,.199),(.329,.008,.207),"112432",.003)
    s.tag((.48,.507,.260),.282,.041,"MEMORY  SERVICE", "112432", TEXT,u=X,v=Z)
    s.tag((.48,.506,.189),.274,.067,f"MIN   {scene['order_gb']} GB","112432",AQUA,u=X,v=Z)
    s.tag((.48,.506,.123),.251,.024,"REMOVE    /    FIT    /    POST","112432","aac5c2",u=X,v=Z)
    s.tag((.474,-.312,.0009),.194,.046,f"ORDER     {scene['order_gb']} GB","f9f1d2",INK)
    s.box((.843,.481,.25),(.051,.051,.50),"9aa4ad",.003,metal=.7)
    s.box((.843,.255,.487),(.07,.479,.038),"303d48",.007)
    s.box((.843,.244,.464),(.052,.441,.009),"e6f5ff",.003,glow=2.)
    for k in range(2):
        s.box((.847,-.103+k*.068,.013),(.136,.042,.026),("cd7b39",DARK)[k],.011)
        s.cyl((.762,-.103+k*.068,.013),.006,.073,STEEL,X,metal=.7)
    for j in range(3):
        s.box((.815,-.325+j*.053,.012),(.129,.05,.024),DARK,.004)
        for k in range(5):
            s.fastener((.768+k*.023,-.325+j*.053,.025),.006)
    s.box((.377,.724,.323),(1.26,.027,.58),"3d4e55",.006)
    for i in range(19):
        for j in range(7):
            s.cyl((-.15+i*.058,.709,.17+.061*j),.005,.003,"131d22",Y,8)
    for i in range(6):
        x=.059+i*.061
        s.cyl((x,.666,.404),.012,.177,STEEL,metal=.7)
        s.cyl((x,.666,.297),.025,.139,("d98536","202c35","3d7b76")[i%3])
        s.pipe([(x,.709,.355),(x,.659,.355),(x,.659,.379)],.007,STEEL)
    for i in range(3):
        s.box((.222,-.482+i*.055,.027),(.234,.051,.054),"43525d",.003)
        for j in range(4):
            s.cyl((.147+j*.051,-.482+i*.055,.066),.012,.037,STEEL,metal=.7)


def circuit(s,scene):
    x,y=scene["socket"]
    s.box((.483,.093,.00036),(.462,.353,.00055),"1d3933")
    for t in (-1,1):
        s.box((.483+t*.238,.093,.022),(.01,.372,.044),"323e46",.003,metal=.44)
        s.box((.483,.093+t*.182,.022),(.485,.011,.044),"323e46",.003,metal=.44)
        for u in (-1,1):
            s.fastener((.483+t*.238,.093+u*.161,.044),.005)
    for j in range(22):
        k=.282+j*.015
        s.box((k,.112,.0008),(.0008,.15,.0003),"547763")
        s.box((k,.097,.0009),(.002,.002,.0004),COPPER)
    # Processor cooler and power delivery stage, clear of the slot approach.
    s.box((.327,.029,.008),(.094,.119,.016),DARK,.004)
    for j in range(16):
        s.box((.285+j*.0056,.029,.031),(.0022,.088,.034),STEEL,.0005,metal=.68)
    s.cyl((.327,.029,.053),.038,.01,DARK)
    for j in range(9):
        import math
        a=j*math.tau/9
        s.box((.327+.022*math.cos(a),.029+.022*math.sin(a),.059),
              (.027,.009,.002),"737d83",.0009,R=rot(Z,a+.26))
    s.cyl((.327,.029,.061),.011,.004,"343e49")
    for j in range(7):
        s.cyl((.683,-.044+j*.028,.011),.009,.021,"6d7a83",metal=.6)
        s.cyl((.683,-.044+j*.028,.022),.007,.0015,"c3c8c6",metal=.75)
    for a,b in [scene["socket"],scene["return"],*(c["at"] for c in scene["spares"])]:
        for sign in (-1,1):
            s.box((a+sign*.075,b,.012),(.008,.052,.024),"264354",.002)
            s.box((a,b+sign*.019,.004),(.139,.006,.008),DARK,.001)
    s.tag((x,y-.045,.0012),.117,.018,"DIMM   01",INK,TEXT)
    a,b=scene["return"]
    s.tag((a,b-.049,.0012),.122,.021,"QUARANTINE","be592d",TEXT)
    keyboard(s,scene,"unlatch","EJECT","ce6926")
    keyboard(s,scene,"power","POST","127364")
    s.group("gate")
    s.box((0,0,0),(.024,.041,.011),"d89842",.002,metal=.46)
    s.box((.018,0,-.032),(.012,.027,.068),"434d54",.002)
    s.group("led")
    s.cyl((.63,.115,.004),.007,.007,"54ffa8",glow=1.6)
    s.group("room")
    s.cyl((.63,.115,.002),.009,.004,"263c41")


def make(w):
    s=Scene()
    workbench(s,w.scene)
    circuit(s,w.scene)
    module(s,"faulty",0,0)
    for i,c in enumerate(w.scene["spares"]):
        module(s,str(i),c["gb"],c["mhz"])
    panda(s)
    return Camera(s,(.34,0,.18),1.09,(-.21,-1.14,1.65),(.843,.24,.46),(.42,.61,.75),1.24)


def picture(w,g,width,height,view):
    if w.camera is None:w.camera=make(w)
    f=update(w)
    f["gate"]=body_pose(w.b,w.gate,0)
    f["led"]=pose() if g.installed is not None else None
    views={
        "station":((1.12,-1.24,1.00),(.328,.015,.244),36.5),
        "insert":((.835,-.547,.431),(.477,0,.07),34),
        "main":((.65,-.88,1.115),(.426,.012,.078),35),
    }
    return frame(w,view,views,width,height)

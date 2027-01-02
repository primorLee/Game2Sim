"""Original industrial geometry. Decorative geometry is not used by scoring."""
import math
from pathlib import Path
import pybullet as p

SLATE = (.14,.21,.27,1)
STEEL = (.36,.48,.55,1)
LIGHT = (.68,.79,.81,1)
RUST = (.58,.32,.20,1)
BRASS = (.87,.59,.19,1)
BLACK = (.045,.060,.075,1)
LIME = (.29,.75,.39,1)
WHITE = (.94,.95,.85,1)

# Low-resolution stencils as actual visible scene geometry.
FONT = {
    "A": ("010","101","111","101","101"), "B": ("110","101","110","101","110"),
    "C": ("011","100","100","100","011"), "D": ("110","101","101","101","110"),
    "E": ("111","100","110","100","111"), "F": ("111","100","110","100","100"),
    "G": ("011","100","101","101","011"), "H": ("101","101","111","101","101"),
    "I": ("111","010","010","010","111"), "K": ("101","101","110","101","101"), "L": ("100","100","100","100","111"),
    "M": ("101","111","111","101","101"), "N": ("101","111","111","111","101"),
    "O": ("010","101","101","101","010"), "P": ("110","101","110","100","100"),
    "R": ("110","101","110","101","101"), "S": ("011","100","010","001","110"),
    "T": ("111","010","010","010","010"), "U": ("101","101","101","101","111"),
    "W": ("101","101","111","111","101"), "1": ("010","110","010","010","111"),
    "2": ("110","001","010","100","111"),
}

def box(center,half,rgba,yaw=0):
    return (p.GEOM_BOX,center,half,0.,0.,rgba,p.getQuaternionFromEuler((0,0,yaw)))

def cylinder(center,radius,length,rgba,orientation=(0,0,0,1)):
    return (p.GEOM_CYLINDER,center,(0.,0.,0.),radius,length,rgba,orientation)

def sphere(center,radius,rgba):
    return (p.GEOM_SPHERE,center,(0.,0.,0.),radius,0.,rgba,(0,0,0,1))

def shape(call,primitives):
    return call("createVisualShapeArray",
                shapeTypes=[v[0] for v in primitives],
                visualFramePositions=[v[1] for v in primitives],
                halfExtents=[v[2] for v in primitives],
                radii=[v[3] for v in primitives],lengths=[v[4] for v in primitives],
                rgbaColors=[v[5] for v in primitives],visualFrameOrientations=[v[6] for v in primitives])

def visual(call,primitives,xyz=(0,0,0)):
    return call("createMultiBody",baseMass=0,baseCollisionShapeIndex=-1,
                baseVisualShapeIndex=shape(call,primitives),basePosition=xyz)

def stencil(call,text,xyz,scale=.009):
    # TinyRenderer only renders a bounded number of shapes in one compound;
    # model each character separately to keep the marks visible.
    for k,ch in enumerate(text):
        if ch not in FONT:
            continue
        dx=(4*k-2*(len(text)-1))*scale
        bricks=[]
        for row,line in enumerate(FONT[ch]):
            for col,on in enumerate(line):
                if on=="1":
                    bricks.append(box((dx+(col-1)*scale,(2-row)*scale,0),
                                        (.44*scale,.44*scale,.0007),WHITE))
        visual(call,bricks,xyz)

def decorate_floor(call, xy, concrete, brushed):
    # The work cell sits in a separate concrete bay, not in a white void.
    bay=visual(call,[box((0,0,-.096),(2.65,1.95,.025),(.19,.23,.26,1)),
                 box((0,1.30,.115),(2.05,.045,.20),(.31,.35,.37,1)),
                 box((-1.92,.18,.110),(.041,1.16,.19),(.30,.34,.36,1)),
                 box((1.84,.14,.104),(.058,.89,.18),(.26,.30,.32,1))])
    call("changeVisualShape",bay,-1,textureUniqueId=concrete)
    for lx in (-.81,.0,.81):
        visual(call,[box((lx,-.747,.39),(.035,.020,.14),STEEL),
                     box((lx,-.665,.521),(.097,.076,.015),SLATE),
                     box((lx,-.651,.504),(.089,.060,.004),WHITE)])
    visual(call,[box((.29,-.18,.035),(.095,.027,.003),SLATE)])
    stencil(call,"BELT SELECT",(.29,-.174,.039),.0036)
    for x in (-1.55,1.51):
        for y in (-.48,.45):
            visual(call,[box((x,y,.034),(.108,.064,.021),BLACK),
                         box((x,y,.080),(.086,.052,.028),STEEL),
                         box((x,y,.112),(.063,.049,.005),BRASS)])
    for x in (-1.14,-.84,-.54,-.24,.06,.36,.66,.96,1.14):
        visual(call,[box((x,0,.0008),(.0015,.735,.001),(0.19,.24,.28,1))])
    for y in (-.72,-.32,0,.32,.72):
        visual(call,[box((0,y,.0011),(1.21,.0016,.001),(0.19,.24,.28,1))])
    for x in (-1.16,1.16):
        visual(call,[box((x,0,.004),(.012,.69,.002),BRASS),box((x,0,.007),(.007,.65,.001),BLACK)])
    for i in range(11):
        x=-1.06+i*.21
        visual(call,[box((x,-.286,.004),(.06,.008,.002),BRASS)])
    for i in range(13):
        x=-1.17+i*.197
        visual(call,[box((x,.707,.004),(.055,.01,.002),BRASS)])
    # Peripheral, always behind the working row. The robot's collision
    # model remains the tabletop and sockets; this framing is decorative.
    for x in (-1.228,1.228):
        for y in (-.744,.744):
            visual(call,[box((x,y,.18),(.031,.027,.18),STEEL),
                         box((x,y,.016),(.052,.049,.016),SLATE)])
        visual(call,[box((x,0,.359),(.021,.738,.022),STEEL),
                     box((x,0,.384),(.026,.738,.007),LIGHT)])
    visual(call,[box((0,-.732,.125),(1.17,.019,.122),SLATE),
                 box((0,-.711,.245),(1.17,.018,.008),LIGHT),
                 box((0,-.709,.045),(1.17,.011,.014),BRASS)])
    # Preheating, gear and belt assembly industrial modules with sheet
    # metal housings, inspection stripes, status lamps and original marks.
    for label,x,half,c in (("FURNACE",-.715,.269,RUST),("GEAR",-.212,.177,SLATE),
                           ("BELT",.421,.384,SLATE)):
        machine=visual(call,[box((x,-.592,.074),(half,.067,.074),c),
                     box((x,-.591,.149),(half,.069,.007),STEEL),
                     box((x,-.523,.076),(half-.014,.005,.036),BLACK),
                     box((x,-.517,.106),(half-.031,.007,.004),LIGHT),
                     box((x+half-.031,-.565,.161),(.014,.020,.004),LIME),
                     box((x-half+.025,-.568,.161),(.012,.017,.004),BRASS)])
        call("changeVisualShape",machine,-1,textureUniqueId=brushed)
        for z in (.047,.076):
            for n in range(8):
                visual(call,[box((x-half+.038+n*(2*half-.076)/7,-.517,z),
                                 (.003,.004,.012),STEEL)])
        stencil(call,label,(x,-.610,.157),.009)
    for lab,x,y in (("RAW STOCK",-.61,.655),("OUTBOUND",.54,.640)):
        visual(call,[box((x,y,.021),(.22,.038,.017),SLATE),box((x,y,.039),(.214,.034,.002),STEEL)])
        stencil(call,lab,(x,y,.042),.009)
    for tag,(x,y) in xy.items():
        color=BRASS if tag.startswith("ship") else (LIGHT if tag.endswith("out") else STEEL)
        # Flush faceplate; strips intentionally below side-finger height.
        visual(call,[box((x,y,.034),(.070,.066,.003),BLACK),
                     box((x-.059,y,.038),(.005,.060,.0017),color),
                     box((x+.059,y,.038),(.005,.060,.0017),color),
                     box((x,y+.059,.038),(.060,.005,.0017),color),
                     box((x,y-.059,.038),(.060,.005,.0017),color)])

def part_primitives(kind):
    """Original material-display tops on the common smooth gripper fixture."""
    un = [cylinder((0,0,-.0015),.029,.043,SLATE),cylinder((0,0,-.019),.030,.008,STEEL)]
    if kind=="plate":
        for i in range(3):
            off=(i-1)*.003
            un += [box((off,0,.0208+.0023*i),(.022,.018,.00085),(.69+i*.062,.76+i*.052,.82+i*.048,1)),
                   box((off,-.0178,.0208+.0023*i),(.022,.0007,.00085),(.32,.40,.46,1))]
    elif kind=="gear":
        un += [cylinder((0,0,.0209),.018,.0104,STEEL),
               cylinder((0,0,.0262),.008,.0008,BLACK)]
        for i in range(10):
            theta=i*math.tau/10
            un += [box((.020*math.cos(theta),.020*math.sin(theta),.022),
                        (.005,.0038,.0045),(.67,.74,.76,1),theta)]
    elif kind=="belt":
        un += [box((0,0,.020),(.023,.017,.002),(.48,.32,.13,1)),
               box((0,0,.023),(.020,.013,.0012),BLACK)]
        for x in (-.022,.022):
            un += [box((x,0,.025),(.0027,.017,.0025),(.95,.69,.19,1))]
        for y in (-.012,-.006,0,.006,.012):
            un += [box((0,y,.025),(.019,.00145,.0017),(.53,.60,.63,1))]
    else:
        raise ValueError(kind)
    # Match the original native 46 mm carrier and do not widen the grasp bands.
    return [(t,(c[0]*.7667,c[1]*.7778,c[2]),(h[0]*.7667,h[1]*.7778,h[2]),
             r*.7722,l,col,ori) for t,c,h,r,l,col,ori in un]


def part_shape(call,kind):
    if kind in ("ore","coal"):
        path=Path(__file__).with_name("models")/(kind+".obj")
        return call("createVisualShape",p.GEOM_MESH,fileName=str(path),meshScale=(.7667,.7778,1.))
    return shape(call,part_primitives(kind))


def decorate_panda(call, xy, concrete, brushed):
    """Compact original processing cell; all service hatches in arm reach."""
    from env.layout import SELECTOR
    floor=visual(call,[box((0,0,-.071),(3.1,2.6,.030),(.22,.27,.30,1))])
    call("changeVisualShape",floor,-1,textureUniqueId=concrete)
    # Rear modular industrial wall and original machine bank behind reach.
    visual(call,[box((-.85,.0,.24),(.045,1.08,.29),SLATE),
        box((-.80,.0,.52),(.035,1.08,.020),STEEL),
        box((-.95,0,.90),(.04,1.60,.90),(.30,.35,.37,1)),
        box((.17,1.36,.90),(1.13,.05,.90),(.32,.36,.38,1)),
        box((.17,1.30,.36),(1.13,.02,.035),BRASS),
        box((.17,1.30,1.41),(1.13,.025,.02),STEEL)])
    # Visible diffuse shop fixtures and cable rail: above every supported reach.
    for x,y in ((-.22,-.69),(.42,-.69)):
        visual(call,[box((x,y,1.48),(.31,.078,.020),SLATE),
                     box((x,y,1.455),(.285,.058,.009),(.93,.93,.85,1)),
                     box((x-.25,y,1.59),(.003,.003,.091),BLACK),
                     box((x+.25,y,1.59),(.003,.003,.091),BLACK)])
    for y,label in ((-.70,"FURNACE"),(0.,"GEAR"),(.70,"BELT")):
        machine=visual(call,[box((-.57,y,.16),(.16,.25,.165),RUST if y<0 else SLATE),
           box((-.56,y,.333),(.17,.255,.012),STEEL),
           box((-.397,y,.19),(.008,.18,.084),BLACK),
           box((-.39,y,.29),(.006,.19,.012),LIGHT),
           box((-.39,y+.203,.31),(.009,.018,.014),LIME)])
        call("changeVisualShape",machine,-1,textureUniqueId=brushed)
        for i in range(8):
            visual(call,[box((-.386,y-.15+i*.043,.19),(.006,.008,.065),STEEL)])
        # Dark panel seam, four screw heads, and side hood give the
        # machine bank recognizable workshop construction without touchable props.
        visual(call,[box((-.563,y,.347),(.142,.209,.0014),(.23,.29,.32,1)),
                     box((-.405,y,.328),(.013,.210,.008),STEEL),
                     box((-.411,y,.327),(.004,.203,.006),BLACK),
                     box((-.422,y-.193,.103),(.026,.014,.006),BRASS)])
        for xx in (-.703,-.432):
            for yy in (y-.220,y+.220):
                visual(call,[cylinder((xx,yy,.348),.006,.005,LIGHT)])
        stencil(call,label,(-.57,y,.355),.008)
    # Power isolation strip and numbered work hatches, all visible.
    for x,y in xy.values():
        visual(call,[box((x,y,.029),(.058,.058,.004),BLACK),
            box((x-.047,y,.038),(.004,.047,.002),STEEL),
            box((x+.047,y,.038),(.004,.047,.002),STEEL),
            box((x,y-.047,.038),(.047,.004,.002),STEEL),
            box((x,y+.047,.038),(.047,.004,.002),STEEL)])
    labels={"fuel":"COAL","ore":"ORE","plate_out":"PLATE","gear_in":"GEAR IN",
        "gear_out":"GEAR","belt_plate":"PLATE IN","belt_gear":"GEAR IN",
        "belt_out0":"BELT","belt_out1":"BELT","coal":"COAL"}
    for name,(x,y) in xy.items():
        label=labels.get(name,"SHIP" if name.startswith("ship") else "ORE")
        stencil(call,label,(x,y-.054,.043),.0021)
    stencil(call,"SELECT",(*SELECTOR[:1],SELECTOR[1]-.044,.045),.003)
    for i in range(12):
        visual(call,[box((-.06+i*.070,-.756,.001),(.025,.012,.002),BRASS)])

def decorate_industrial_context(call, concrete, brushed):
    """Backdrop on existing perimeter wall, outside the two robots' workcell;
    visual shapes have no new collision geometry or gameplay roles.
    """
    gray=(.40,.45,.46,1); edge=(.16,.22,.24,1); steel=(.57,.65,.66,1)
    paint=(.18,.39,.40,1); glow=(.83,.91,.92,1); copper=(.54,.29,.13,1)
    # Existing rear X wall is at -0.95; its inner surface is -0.91.
    # These cladding panels remain behind the machine bank and at x < -0.87.
    for j in range(6):
        y=-1.34+j*.53
        surf=visual(call,[box((-.908,y,.91),(.001,.260,.48),gray)])
        call("changeVisualShape",surf,-1,textureUniqueId=concrete)
        visual(call,[box((-.903,y-.261,.92),(.006,.005,.48),edge),
                     box((-.902,y,.48),(.007,.255,.006),paint)])
    # Industrial windows, recessed frame and translucent-looking sky.
    # They are graphical wall details, not traversable windows.
    for y in (-.88,0,.88):
        frame=[box((-.899,y,1.11),(.004,.34,.246),edge),
               box((-.892,y,1.11),(.002,.308,.207),glow)]
        for u in (-.309,0,.309):
            frame.append(box((-.887,y+u,1.11),(.007,.009,.207),edge))
        for v in (-.207,0,.207):
            frame.append(box((-.887,y,1.11+v),(.007,.308,.010),edge))
        visual(call,frame)
        # thin sill, window's visible thickness, exterior lit upper panes
        visual(call,[box((-.882,y,.887),(.019,.34,.009),steel),
                     box((-.886,y+.143,1.203),(.001,.136,.083),(.76,.85,.89,1)),
                     box((-.886,y-.143,1.203),(.001,.136,.083),(.76,.85,.89,1))])
    # Pipes lie above machine covers and beyond working contact space.
    orient_y=p.getQuaternionFromEuler((math.pi/2,0,0))
    for z,clr in ((.61,copper),(.69,steel),(.77,paint)):
        visual(call,[cylinder((-.882,0,z),.012,2.38,clr,orient_y)])
        for y in (-1.0,-.53,0,.53,1.0):
            visual(call,[cylinder((-.881,y,z),.017,.025,steel,orient_y),
                         box((-.889,y,z),(.016,.011,.030),edge)])
    # The adjacent Y wall is at y=1.36, outside the physical worktop.
    for x in (-.23,.22,.67,1.09):
        surf=visual(call,[box((x,1.308,.93),(.219,.001,.49),gray)])
        call("changeVisualShape",surf,-1,textureUniqueId=concrete)
        visual(call,[box((x-.22,1.301,.93),(.005,.006,.49),edge)])
    # Large ventilation grille and fan on service wall (not on tabletop).
    oy=p.getQuaternionFromEuler((math.pi/2,0,0))
    for x in (-.14,.55):
        visual(call,[box((x,1.295,1.03),(.182,.008,.182),edge),
                     cylinder((x,1.277,1.03),.153,.018,steel,oy),
                     cylinder((x,1.264,1.03),.137,.009,edge,oy),
                     cylinder((x,1.253,1.03),.022,.010,steel,oy)])
        blades=[]
        for j in range(7):
            theta=j*math.tau/7
            q=p.getQuaternionFromEuler((0,theta,0))
            blades.append((p.GEOM_BOX,(x+.065*math.sin(theta),1.247,1.03+.065*math.cos(theta)),(.018,.004,.045),0.,0.,paint,q))
        visual(call,blades)
        grille=[box((x+i*.020,1.241,1.03),(.002,.002,.145),steel) for i in range(-7,8)]
        visual(call,grille[:8]);visual(call,grille[8:])
    # Power-conduit across the top of the service wall.
    ox=p.getQuaternionFromEuler((0,math.pi/2,0))
    for z,clr in ((1.30,copper),(1.365,edge)):
        visual(call,[cylinder((.20,1.285,z),.015,1.76,clr,ox)])
        for x in (-.50,-.10,.30,.70):
            visual(call,[cylinder((x,1.285,z),.020,.028,steel,ox)])
    # Flush dark wear bands and paint markings only beyond the working surface.
    for x in (-1.44,1.44):
        for j in range(7):
            visual(call,[box((x,-.65+j*.21,-.038),(.03,.070,.001),(.70,.52,.19,1),math.pi/5)])

def decorate_distinct_machine_faces(call):
    """Identity of the already-present source-inspired machine bank.
    All additions are fixed scenic shell details outside the working pads.
    We do not depict a functioning feeder or extend a fake conveyor into
    the workspace; actual material routing still uses the documented sockets.
    """
    soot=(.12,.15,.16,1); brick=(.48,.36,.25,1); iron=(.35,.44,.46,1)
    yellow=(.76,.55,.17,1); teal=(.15,.36,.37,1); orange=(.79,.32,.12,1)
    # Furnace: brick courses and a dark blast-facing aperture in existing
    # housing, plus a rear extraction stack, all away from input/output pads.
    y=-.70
    bricks=[]
    for j,z in enumerate((.115,.143,.171,.199,.227,.255)):
        for i in range(9):
            yy=y-.208+i*.051+(j%2)*.012
            if abs(yy-y)<.079 and z<.205:continue
            bricks.append(box((-.374,yy,z),(.003,.0235,.0125),brick if (i+j)%3 else (.40,.30,.23,1)))
    for i in range(0,len(bricks),12):visual(call,bricks[i:i+12])
    visual(call,[box((-.368,y,.154),(.002,.077,.045),soot),
                 box((-.365,y,.122),(.003,.071,.008),orange),
                 box((-.369,y,.205),(.003,.093,.006),iron)])
    visual(call,[cylinder((-.68,y,.425),.046,.15,soot),
                 cylinder((-.68,y,.506),.056,.013,iron),
                 cylinder((-.68,y,.516),.040,.012,soot),
                 box((-.68,y,.342),(.072,.064,.014),iron)])
    # Gear cell: distinctive cast casing and fixed mechanical display, with
    # real tooth profiles and central shaft visible rather than generic vent.
    def cog(cx,cy,cz,r,teeth,col):
        orient=p.getQuaternionFromEuler((0,math.pi/2,0))
        objs=[cylinder((cx,cy,cz),r*.8,.012,col,orient),
              cylinder((cx+.008,cy,cz),r*.23,.012,soot,orient)]
        for j in range(teeth):
            t=j*math.tau/teeth
            q=p.getQuaternionFromEuler((t,0.,0.))
            objs.append((p.GEOM_BOX,(cx,cy+r*.84*math.cos(t),cz+r*.84*math.sin(t)),(.006,.012,.010),0.,0.,col,q))
        return objs
    visual(call,[box((-.371,0,.19),(.007,.165,.105),teal),
                 box((-.362,0,.19),(.003,.145,.088),soot)])
    for args in ((-.353,-.049,.19,.060,12,iron),(-.353,.051,.19,.048,10,yellow)):
        objs=cog(*args)
        for j in range(0,len(objs),12):visual(call,objs[j:j+12])
    # Belt assembler: fixed ribbed roller display mounted in machine fascia.
    # The rollers sit inside the far shell (no simulated external conveyor).
    y=.70
    visual(call,[box((-.372,y,.19),(.008,.17,.105),teal),
                 box((-.362,y,.19),(.006,.151,.086),soot),
                 box((-.352,y-.152,.19),(.004,.009,.083),yellow),
                 box((-.352,y+.152,.19),(.004,.009,.083),yellow)])
    roller_orient=p.getQuaternionFromEuler((math.pi/2,0,0))
    for z in (.114,.143,.172,.201,.230,.259):
        visual(call,[cylinder((-.351,y,z),.009,.279,iron,roller_orient)])
    # Visible closed feeder/utility trunks link the original installations
    # behind them. They are high on the backdrop, not an actionable belt.
    orient_y=p.getQuaternionFromEuler((math.pi/2,0,0))
    visual(call,[cylinder((-.746,0,.405),.024,1.38,iron,orient_y)])
    for y in (-.70,0,.70):
        visual(call,[cylinder((-.746,y,.405),.031,.037,soot,orient_y),
                     cylinder((-.746,y,.363),.019,.082,teal),
                     box((-.746,y,.325),(.031,.031,.010),iron)])

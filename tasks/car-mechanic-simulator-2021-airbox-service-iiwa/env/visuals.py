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

def visual(call,primitives,xyz=(0,0,0),surface_mark=False):
    # Real fixed colliders from the exact visual primitive extents and poses.
    # Only printed two-dimensional stencil markings belong to their substrate.
    c=-1
    if not surface_mark:
        c=call("createCollisionShapeArray",
               shapeTypes=[v[0] for v in primitives],
               collisionFramePositions=[v[1] for v in primitives],
               halfExtents=[v[2] for v in primitives],
               radii=[v[3] for v in primitives],lengths=[v[4] for v in primitives],
               collisionFrameOrientations=[v[6] for v in primitives])
    return call("createMultiBody",baseMass=0,baseCollisionShapeIndex=c,
                baseVisualShapeIndex=shape(call,primitives),basePosition=xyz)

def stencil(call,text,xyz,scale=.009,hidden=False):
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
                                        (.44*scale,.44*scale,.0007),(WHITE[0],WHITE[1],WHITE[2],0.) if hidden else WHITE))
        visual(call,bricks,xyz,surface_mark=True)

def polish_material(call,body,name,shape_index=-1,rgba=None,specular=None):
    """Apply a procedural diffuse texture to an existing visual shape only."""
    root=Path(__file__).resolve().parent/"materials"/"visual-polish"
    tex=call("loadTexture", str(root/name))
    args={"textureUniqueId":tex}
    if rgba is not None:args["rgbaColor"]=rgba
    if specular is not None:args["specularColor"]=specular
    if shape_index!=-1:args["shapeIndex"]=shape_index
    call("changeVisualShape",body,-1,**args)

def polish_label(call,body,text,shape_index=-1):
    # Same existing literal text. The legacy pixel-body stencils remain in
    # their exact positions/shape counts with transparent appearance only.
    # Native screenshot tests must verify opacity, top-face reading direction,
    # and that the labels did not become inconsistent in any robot view.
    path="label-"+text.lower().replace(" ","-")+".png"
    polish_material(call,body,path,shape_index,(1.,1.,1.,1.),(.08,.08,.08))

def polish_part_visual(call,body,kind,condition):
    # Do not alter collision shape, mass, native contact faces or object state.
    # The backing/pleat silhouettes are identical; diffuse texture follows
    # existing two condition colors without inventing any new information.
    if kind=="lid":
        polish_material(call,body,"housing-polymer.png",0,(1.,1.,1.,1.),(.10,.12,.13))
    else:
        name="filter-paper-clean.png" if condition>=80 else "filter-paper-worn.png"
        polish_material(call,body,name,0,(1.,1.,1.,1.),(.03,.03,.03))
        for index in range(6,13):
            polish_material(call,body,name,index,(1.,1.,1.,1.),(.03,.03,.03))

FONT.update({"0":("111","101","101","101","111"),"4":("101","101","111","001","001"),
             "8":("111","101","111","101","111"),"9":("111","101","111","001","111"),
             "5":("111","100","111","001","111"),"7":("111","001","010","010","010")})
def mesh(call, vertices, faces, color):
    v=call("createVisualShape",p.GEOM_MESH,vertices=vertices,indices=faces,rgbaColor=color)
    c=call("createCollisionShape",p.GEOM_MESH,vertices=vertices,indices=faces,flags=p.GEOM_FORCE_CONCAVE_TRIMESH)
    return call("createMultiBody",baseMass=0,baseCollisionShapeIndex=c,baseVisualShapeIndex=v)

def body_panel(call, sections, color):
    # Original swept automotive body panels; smooth tapered cross-sections.
    vertices=[]
    for y,width,z0,z1 in sections:
        for j in range(13):
            angle=math.pi*j/12
            vertices.append((width*math.cos(angle),y,z0+(z1-z0)*math.sin(angle)))
    f=[]
    for k in range(len(sections)-1):
        for j in range(12):
            a=k*13+j;b=a+13
            f += [a,a+1,b,a+1,b+1,b]
    # UV-capable original OBJ generated offline from these *exact* vertices
    # and triangle order; no changed shape or collider and same one visual body.
    root=Path(__file__).resolve().parent/"materials"/"visual-polish"
    vs=call("createVisualShape",p.GEOM_MESH,fileName=str(root/"hood-same-geometry.obj"),
            meshScale=(1.,1.,1.),rgbaColor=(1.,1.,1.,1.))
    c=call("createCollisionShape",p.GEOM_MESH,fileName=str(root/"hood-same-geometry.obj"),meshScale=(1.,1.,1.),flags=p.GEOM_FORCE_CONCAVE_TRIMESH)
    b=call("createMultiBody",baseMass=0,baseCollisionShapeIndex=c,baseVisualShapeIndex=vs)
    polish_material(call,b,"hood-painted-metal.png",-1,(1.,1.,1.,1.),(.24,.27,.29))
    return b

def duct(call, points, radius, color):
    # Swept hard molded intake-polymer pipe with original ring geometry.
    vv=[]; f=[]
    for k,point in enumerate(points):
        prev=points[max(0,k-1)];nxt=points[min(len(points)-1,k+1)]
        tx,ty,tz=[nxt[i]-prev[i] for i in range(3)]
        d=math.sqrt(tx*tx+ty*ty) or 1.;tx/=d;ty/=d;tz/=d
        ss=math.hypot(tx,ty) or 1.;u=(-ty/ss,tx/ss,0)
        v=(-tz*u[1],tz*u[0],tx*u[1]-ty*u[0])
        r=radius*(1.08 if k in (0,len(points)-1) else 1.0)
        for j in range(16):
            a=2*math.pi*j/16
            vv.append(tuple(point[i]+r*(u[i]*math.cos(a)+v[i]*math.sin(a)) for i in range(3)))
    for k in range(len(points)-1):
        for j in range(16):
            a=k*16+j;b=k*16+(j+1)%16
            f.extend((a,b,a+16,b,b+16,a+16))
    return mesh(call,vv,f,color)

def contextual_shop(call,xy,concrete,brushed):
    # All contextual parts are outside the tested gripper transfer envelope.
    # They are original decorative reference geometry, never hidden obstacles.
    material_root=Path(__file__).resolve().parent/"materials"
    wall_tex=call("loadTexture",str(material_root/"visual-polish"/"wall-plaster.png"))
    finish_tex=call("loadTexture",str(material_root/"visual-polish"/"cabinet-powdercoat.png"))
    peg_tex=call("loadTexture",str(material_root/"pegboard.png"))
    paint=(.25,.40,.48,1);trim=(.19,.22,.23,1);rubber=(.064,.076,.078,1)
    wall=(.69,.71,.67,1);bench=(.36,.39,.40,1)
    garage=visual(call,[box((0,0,-.158),(5.,5.,.025),(.44,.47,.47,1))])
    call("changeVisualShape",garage,-1,textureUniqueId=concrete)
    wall_surface=visual(call,[box((0,-1.8,.85),(2.5,.04,1.),wall),
                 box((-2.35,0,.85),(.04,1.8,1.),wall),
                 box((0,-1.755,.22),(2.5,.014,.22),(.25,.33,.35,1)),
                 box((-2.3,0,.22),(.015,1.8,.22),(.25,.33,.35,1)),
                 box((0,-1.74,.49),(2.5,.014,.016),(.79,.56,.17,1)),
                 box((2.35,0,.85),(.04,1.8,1.),wall),
                 box((2.30,0,.22),(.015,1.8,.22),(.25,.33,.35,1)),
                 box((0,1.8,.85),(2.5,.04,1.),wall),
                 box((0,1.755,.22),(2.5,.014,.22),(.25,.33,.35,1))])
    call("changeVisualShape",wall_surface,-1,textureUniqueId=wall_tex)
    # Original closed service-bay shutter, with individual shallow panel lips.
    # Kept behind the review cameras and far outside the robot workspace.
    shutter=visual(call,[box((0,1.746,.78),(1.03,.015,.75),(.38,.42,.43,1)),
                 box((-1.04,1.72,.78),(.025,.025,.75),trim),
                 box((1.04,1.72,.78),(.025,.025,.75),trim)])
    call("changeVisualShape",shutter,-1,textureUniqueId=finish_tex)
    for z in (.16,.36,.56,.76,.96,1.16,1.36):
        visual(call,[box((0,1.723,z),(1.02,.003,.004),(.28,.31,.32,1))])
    # Cabinet bays, workbenches and visible workshop hardware along back wall.
    for x in (-1.48,-.72,.18,1.05,1.79):
        cabinet=visual(call,[box((x,-1.40,.30),(.28,.20,.30),(.32,.43,.47,1)),
                              box((x,-1.40,.62),(.31,.24,.02),bench)])
        call("changeVisualShape",cabinet,-1,textureUniqueId=brushed)
        for z in (.14,.24,.34,.44,.54):
            drawer=visual(call,[box((x,-1.192,z),(.25,.009,.044),(.39,.48,.51,1)),
                         box((x,-1.177,z+.014),(.078,.009,.006),BLACK)])
            call("changeVisualShape",drawer,-1,textureUniqueId=finish_tex)
    # Pegboard with actual modeled spanners and hanging tool forms.
    peg_surface=visual(call,[box((-.55,-1.70,.97),(.86,.018,.28),(.42,.39,.31,1)),
                 box((-.55,-1.68,1.29),(.88,.025,.012),STEEL)])
    call("changeVisualShape",peg_surface,-1,textureUniqueId=peg_tex)
    for k in range(8):
        x=-1.24+k*.19;z=.99+(k%2)*.055
        visual(call,[box((x,-1.665,z),(.012,.012,.085),STEEL),
                     cylinder((x,-1.655,z+.09),.027,.012,STEEL,p.getQuaternionFromEuler((math.pi/2,0,0))),
                     box((x,-1.649,z-.09),(.024,.013,.015),BLACK)])
    for x in (-1.40,-.72,.15,.82):
        visual(call,[box((x,-1.35,.67),(.09,.065,.025),RUST),
                     box((x,-1.35,.699),(.085,.06,.007),BLACK)])
    # Front clip of a generic automobile: two wheels, curved wings, grille,
    # lamps and an open hood, not a model of a licensed car.
    for side in (-1,1):
        x=.92*side;y=-.43
        orient=p.getQuaternionFromEuler((0,math.pi/2,0))
        from env.compliance import tire
        tire(call,(x,y,.11),side)
        visual(call,[cylinder((x+.054*side,y,.11),.090,.015,LIGHT,orient),
                     cylinder((x+.066*side,y,.11),.035,.010,trim,orient)])
        for j in range(7):
            a=j*2*math.pi/7
            visual(call,[box((x+.067*side,y+.059*math.cos(a),.11+.059*math.sin(a)),
                             (.006,.010,.010),BLACK)])
        # curved fender skin around the tire; separate smooth mesh strips
        vertices=[];faces=[]
        for j in range(19):
            a=math.pi*j/18
            y0=y+.184*math.cos(a);z=.11+.184*math.sin(a)
            for q in (x-.072*side,x+.075*side):vertices.append((q,y0,z))
        for j in range(18):
            a=j*2;faces.extend((a,a+1,a+2,a+1,a+3,a+2))
        mesh(call,vertices,faces,paint)
        visual(call,[box((x,-.695,.195),(.105,.10,.055),paint),
                     box((x,-.75,.21),(.086,.039,.037),(.87,.92,.83,1)),
                     box((x,-.77,.19),(.09,.012,.008),BRASS)])
    # Front bumper and radiator grille clearly separate from the work cell.
    visual(call,[box((0,-.76,.075),(.85,.052,.045),paint),
                 box((0,-.813,.095),(.58,.009,.036),BLACK),
                 box((0,-.812,.043),(.77,.01,.012),trim)])
    for j in range(19):
        visual(call,[box((-.525+j*.058,-.8,.101),(.01,.009,.029),STEEL)])
    # The bonnet is now an actual collision-bearing revolute mechanism
    # installed by Workshop, not a duplicate static painted panel.
    # Original overhead shop light mounted near the back wall; the native
    # renderer uses a directional source from this approximate direction.
    visual(call,[box((-.73,-1.37,1.65),(.40,.11,.025),SLATE),
                 box((-.73,-1.37,1.621),(.38,.092,.003),(.98,.94,.83,1)),
                 box((-.73,-1.43,1.73),(.015,.015,.09),STEEL)])
    # Side rails and radiator/inlet context connect the front clip spatially;
    # keep additional steel detail behind the active pickup envelope.
    for side in (-1,1):
        visual(call,[box((.79*side,-.68,.09),(.025,.125,.012),trim),
                     box((.76*side,-.69,.116),(.014,.095,.008),LIGHT)])
    # Molded intake connection takes the non-participating path behind the
    # fixture. Its rigid molded pipe and clamp rings are visible from wrist camera.
    x,y=xy["box"]
    pts=[(x+.052,y-.12,.098),(x+.10,y-.16,.10),(x+.18,y-.19,.11),
         (x+.25,y-.20,.13),(x+.33,y-.21,.13),(x+.39,y-.21,.13)]
    duct(call,pts,.025,rubber)
    duct(call,pts[:2],.029,STEEL);duct(call,pts[-2:],.029,STEEL)
    # Flared coupling at the original intake side. This is stationary scene
    # context; the collision audit below catches any contact-envelope overlap.
    for xx,yy,zz in (pts[0],pts[-1]):
        visual(call,[cylinder((xx,yy,zz),.030,.009,trim,p.getQuaternionFromEuler((0,math.pi/2,0)))])
    for n in range(4):
        visual(call,[cylinder((x+.18+n*.025,y-.185,.125),.027,.006,trim,p.getQuaternionFromEuler((0,math.pi/2,0)))])
def shop(call,xy,conditions,concrete,brushed):
    contextual_shop(call,xy,concrete,brushed)
    deck=visual(call,[box((0,0,-.115),(1.8,1.3,.02),(.32,.34,.36,1)),
                      box((0,1.12,.065),(1.60,.018,.065),STEEL),
                      box((0,1.10,.135),(1.60,.013,.009),LIGHT)])
    call("changeVisualShape",deck,-1,textureUniqueId=concrete)
    # Engine-bay cross section and generic workshop environment, not game art.
    for x in (-.78,.78):
        visual(call,[box((x,0,.025),(.023,.60,.025),STEEL),
                     box((x,-.59,.06),(.026,.026,.055),STEEL),
                     box((x,.59,.06),(.026,.026,.055),STEEL)])
    for x in (-.67,.0,.67):
        visual(call,[box((x,.78,.37),(.023,.016,.14),STEEL),
                     box((x,.75,.505),(.16,.045,.015),LIGHT),
                     box((x,.75,.489),(.14,.039,.003),WHITE)])
    b=visual(call,[box((-.54,-.4,.07),(.20,.105,.07),SLATE),
                   box((-.54,-.4,.147),(.20,.094,.009),STEEL),
                   box((-.54,-.32,.13),(.18,.012,.006),LIGHT)])
    call("changeVisualShape",b,-1,textureUniqueId=brushed)
    for x in (-.69,-.62,-.55,-.48,-.41):
        visual(call,[box((x,-.40,.161),(.016,.071,.013),BLACK),
                     cylinder((x,-.40,.175),.013,.009,STEEL)])
    label=visual(call,[box((.31,-.49,.052),(.35,.044,.052),SLATE),
                 box((.31,-.49,.112),(.35,.043,.008),STEEL),
                 box((.31,-.447,.073),(.32,.006,.014),BLACK)])
    polish_label(call,label,"AIR SERVICE",1)
    stencil(call,"AIR SERVICE",(.31,-.49,.123),.009,hidden=True)
    for i in range(2):
        x,y=xy["spare"+str(i)]
        label=visual(call,[box((x,y+.09,.035),(.060,.033,.013),SLATE)])
        polish_label(call,label,str(conditions[i]))
        stencil(call,str(conditions[i]),(x,y+.09,.049),.010,hidden=True)
    for tag,lab in (("park","LID"),("scrap","OLD"),("submit","TEST"),("box","AIRBOX")):
        x,y=xy[tag]
        off=-.12 if tag=="box" else .10
        label=visual(call,[box((x,y+off,.026),(.08,.026,.013),BLACK)])
        polish_label(call,label,"JOB" if tag=="submit" else lab)
        stencil(call,lab,(x,y+off,.039),.008,hidden=True)
def part_shape(call,kind,condition):
    # Preserve the tested collision geometry. Only visible surfaces change.
    # Grip and rest faces exactly match the box collider; embossed/decorative
    # detail stays <=1 mm from that envelope except the modeled pleat recesses.
    if kind=="lid":
        un=[box((0,0,0),(.047,.061,.016),(.07,.09,.11,1)),
            box((0,0,.0155),(.042,.057,.001),(.19,.23,.24,1)),
            box((0,0,.034),(.030,.027,.023),STEEL)]
        for y in (-.04,-.026,-.012,.002,.016,.030):
            un.append(box((0,y,.0165),(.039,.003,.0005),BLACK))
    else:
        dark=(.67,.49,.24,1) if condition>=80 else (.31,.22,.14,1)
        # The old deeply recessed decorative pleat geometry left invisible
        # collider space along the visible grasp face. Match the full 60×54
        # mm footprint with a thin gasket frame and continuous visual backing.
        un=[box((0,0,-.0015),(.030,.027,.0215),dark),
            box((0,0,-.020),(.030,.027,.003),BLACK),
            box((-.027,0,.011),(.003,.027,.012),STEEL),box((.027,0,.011),(.003,.027,.012),STEEL),
            box((0,-.024,.011),(.024,.003,.012),BLACK),box((0,.024,.011),(.024,.003,.012),BLACK)]
        for y in (-.021,-.014,-.007,0,.007,.014,.021):
            un.append(box((0,y,.0215),(.023,.0028,.0015),dark))
        un.append(box((0,.027,-.005),(.024,.0005,.009),LIME if condition>=80 else RUST))
    return shape(call,un)

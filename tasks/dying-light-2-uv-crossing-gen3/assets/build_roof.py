"""Build the original bridge, working fixtures, roofs and skyline in Blender 4.5."""
from pathlib import Path
from math import pi, sin, cos, radians
from collections import defaultdict
from random import Random
import bpy
from mathutils import Euler, Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
rng=Random(701)
colors={}
parents={}
geometry=defaultdict(lambda:[[],[]])


def paint(name,c,metal=.0,rough=.53,emission=0.):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    b=m.node_tree.nodes.get("Principled BSDF")
    b.inputs['Base Color'].default_value=(*c,1)
    b.inputs['Metallic'].default_value=metal
    b.inputs['Roughness'].default_value=rough
    if emission:
        b.inputs['Emission Color'].default_value=(*c,1)
        b.inputs['Emission Strength'].default_value=emission
    m.diffuse_color=(*c,1)
    colors[name]=m


for n,c,m,r in [
 ('tarmac',(.043,.053,.070),.16,.58),('seal',(.013,.016,.023),0,.72),
 ('cold',(.172,.194,.221),.66,.5),('silver',(.36,.385,.407),.82,.28),
 ('copper',(.39,.166,.052),.64,.39),('iron',(.065,.075,.085),.78,.48),
 ('primer',(.33,.102,.036),.28,.59),('corn',(.97,.462,.046),.23,.42),
 ('white',(.86,.84,.723),.16,.42),('teal',(.037,.195,.204),.36,.45),
 ('indigo',(.127,.03,.44),.35,.41),('plaster',(.41,.32,.26),.03,.91),
 ('concrete',(.173,.167,.164),.01,.79),('shadow',(.093,.109,.132),.04,.75),
 ('glass',(.041,.078,.137),.5,.23),('slate',(.128,.15,.184),.58,.48)]:
    paint(n,c,m,r)
for n,c,e in [('lamp',(1,.69,.31),7),('window',(.94,.49,.225),2.5),('dusk',(.25,.43,.60),1),
              ('violet',(.36,.032,1.),12.),('go',(.032,1.,.62),5.),('hazard',(.94,.048,.012),8.),
              ('tube',(.731,.824,1.),5.)]:
    paint(n,c,emission=e)


def parent(name):
    global part
    part=name
    p=bpy.data.objects.new(name,None)
    scene.collection.objects.link(p)
    parents[name]=p


def element(pos,verts,faces,color,bevel=0.,rot=None):
    v,f=geometry[(part,color,bevel)]
    start=len(v)
    if rot is not None:
        verts=[rot@Vector(x) for x in verts]
    v.extend((pos[0]+x,pos[1]+y,pos[2]+z) for x,y,z in verts)
    f.extend(tuple(k+start for k in face) for face in faces)


def box(x,y,z,l,w,h,c,bevel=0.,angle=0.,rot=None):
    if angle:
        rot=Euler((0,0,angle)).to_matrix()
    v=[(a*l/2,b*w/2,d*h/2) for d in (-1,1) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    element((x,y,z),v,f,c,bevel,rot)


def rod(a,b,r,c,n=10):
    d=Vector(b)-Vector(a)
    mid=(Vector(a)+Vector(b))*.5
    v=[(r*cos(2*pi*j/n),r*sin(2*pi*j/n),s*d.length*.5) for s in (-1,1) for j in range(n)]
    faces=[tuple(reversed(range(n))),tuple(range(n,n*2))]
    faces.extend((j,(j+1)%n,n+(j+1)%n,j+n) for j in range(n))
    element(mid,v,faces,c,rot=d.to_track_quat('Z','Y').to_matrix())


def label(txt,pos,size,c,rot=(0.,0.,-pi/2)):
    curve=bpy.data.curves.new('stencil','FONT')
    curve.body=txt
    curve.align_x='CENTER'
    curve.align_y='CENTER'
    curve.size=size
    curve.extrude=.0003
    curve.resolution_u=3
    obj=bpy.data.objects.new('mark',curve)
    scene.collection.objects.link(obj)
    obj.location=pos
    obj.rotation_euler=rot
    obj.parent=parents[part]
    obj.data.materials.append(colors[c])
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.convert(target='MESH')
    bpy.context.object.select_set(False)


parent('deck')
box(6,0,-.111,17,4.4,.16,'iron',.016)
for i in range(17):
    x=i-2
    for j in range(4):
        y=(j-1.5)*1.08
        box(x,y,-.016,.993,1.072,.032,rng.choice(['cold','slate','slate']),.004)
        for dx in [-.463,.463]:
            for dy in [-.483,.483]:
                rod((x+dx,y+dy,0),(x+dx,y+dy,.0017),.012,'iron',6)
        for k in range(9):
            pos=x+rng.uniform(-.42,.42),y+rng.uniform(-.41,.41),.00022
            box(*pos,rng.uniform(.03,.16),rng.uniform(.001,.003),.0001,rng.choice(['cold','iron']),angle=rng.uniform(-.15,.15))
    for s in (-1,1):
        box(x,s*1.945,.0005,.987,.034,.0005,'corn')
        box(x,s*.523,.0005,.45,.019,.0006,'white')
        box(x,s*2.13,.047,.995,.072,.096,'teal',.005)
        for k in range(6):
            box(x+k*.16-.40,s*2.013,.0007,.073,.102,.0005,'corn' if k%2 else 'iron',angle=.42*s)
        if i%2==1:
            box(x,s*2.102,.079,.36,.032,.035,'lamp',.004)
for s in (-1,1):
    y=2.2*s
    for k in range(18):
        x=k-2.50
        box(x,y,.49,.065,.08,1.025,'teal',.004)
        box(x,y-s*.034,.71,.066,.024,.18,'corn')
        box(x,y,.09,.118,.104,.154,'iron',.007)
        if k%3==1:
            box(x,y,.98,.098,.12,.165,'seal',.005)
            box(x,y-s*.061,.98,.056,.015,.109,'lamp',.003)
        if k<17:
            for j in range(4):
                z=.13+j*.184
                box(x+.50,y,z,.935,.012,.179,'glass',.002)
                if j<3:
                    box(x+.5,y-s*.017,z+.09,.935,.021,.016,'iron',.002)
    for z,r,c in [(1.036,.044,'corn'),(.778,.027,'silver'),(.119,.022,'copper')]:
        rod((-2.55,y,z),(14.55,y,z),r,c,16)
    for x in [-1.1,3.55,9.55,13.9]:
        box(x,y+s*.055,1.215,.12,.10,2.43,'teal',.006)
        box(x,y-s*.06,2.375,.20,.46,.092,'iron',.013)
        box(x,y-s*.182,2.326,.162,.151,.014,'lamp',.005)
    for j in range(3):
        rod((-2.5,y+s*.086,.24+j*.08),(14.5,y+s*.086,.24+j*.08),.031,'copper',12)
for x in [.2,3.28,4.62,7.012,9.35,11.22,12.15]:
    for s in (-1,1):
        box(x,.125*s,.001,.045,.353,.0008,'white',angle=s*.65)
box(13.54,0,.001,1.67,1.4,.001,'teal')
for s in (-1,1):
    box(13.55,.694*s,.0017,1.70,.018,.0006,'go')
box(12.70,0,.0017,.028,1.40,.001,'go')
label('EXIT',(13.5,0,.0021),.40,'white')
for s in (-1,1):
    box(14.8,1.82*s,1.54,1.05,.98,3.08,'concrete',.018)
    box(14.247,1.372*s,1.71,.03,.061,2.03,'go')
    box(14.24,1.75*s,1.38,.042,.405,.636,'teal',.016)
    label('06',(14.216,1.75*s,1.44),.236,'white',(pi/2,0,-pi/2))
box(14.88,0,3.02,1.2,4.8,.66,'teal',.014)
box(14.210,0,2.96,.12,1.82,.397,'seal',.016)
label('SHELTER',(14.14,0,2.96),.276,'go',(pi/2,0,-pi/2))
box(15.6,0,-.16,2.2,4.4,.30,'tarmac')
box(16.6,0,1.36,.25,4.22,3.28,'teal',.01)
for k in range(9):
    box(16.458,0,.16+k*.29,.04,2.6,.263,'slate',.013)
box(16.40,0,1.41,.052,2.2,.81,'teal',.016)
box(16.36,0,1.10,.018,1.92,.019,'go')
label('SHELTER',(16.36,0,1.525),.361,'go',(pi/2,0,-pi/2))
label('06   /   TRANSIT',(16.36,0,1.242),.126,'white',(pi/2,0,-pi/2))
for s in [-1,1]:
    box(16.218,s*1.401,1.481,.27,.146,2.95,'corn',.023)
    box(16.04,s*1.319,1.44,.127,.071,2.61,'tube',.014)
    for k in range(6):
        box(14.82+.29*k,0,.0015,.081,2.55,.001,'teal')
    for y in [1.3,1.6,1.9]:
        box(15.52,s*y,1.04,1.9,.025,.042,'cold',.006)
for x in [-1.1,3.55,9.55,13.9]:
    box(x,0,2.71,.14,4.57,.15,'teal',.014)
    box(x,0,2.623,.095,1.83,.023,'tube',.002)
    for s in [-1,1]:
        box(x,s*2.25,2.52,.125,.102,.4,'teal',.004)
        rod((x,s*2.245,2.1),(x,s*1.81,2.65),.036,'iron',12)

for n in ('1','2'):
    parent('pad'+n)
    box(0,0,0,.84,.83,.002,'seal')
    box(0,0,.0011,.82,.805,.0004,'corn')
    box(0,0,.0014,.768,.752,.0004,'tarmac')
    for j in range(22):
        y=j*.033-.3465
        box(0,y,.00163,.641,.007,.00016,'iron')
    label('0'+n,(.02,0,.0021),.30,'white')
    for x in [-.358,.358]:
        box(x,0,.002,.015,.59,.0004,'lamp')
    for s in [-1,1]:
        for t in [-1,1]:
            rod((s*.36,t*.342,.001),(s*.36,t*.342,.003),.012,'silver',8)
    parent('gate'+n)
    box(0,1.07,0,.036,2.14,.16,'corn',.006)
    for k in range(11):
        for s in [-1,1]:
            box(.01801*s,.13+.18*k,0,.001,.074,.146,'seal',
                rot=Euler((.36,0.,0.)).to_matrix())
    box(0,.004,0,.065,.089,.198,'iron',.008)
    box(0,2.112,0,.042,.056,.162,'hazard',.002)
    for z in [-.071,.071]:
        box(-.01875,1.11,z,.001,2.0,.006,'white')
    # The root frame is the hinge. The pressure guard has its own body
    # and travels up to 26 mm on the two telescopic guides.
    box(-.019,1.19,0.,.002,.596,.154,'iron',.0008)
    for y in (.978,1.402):
        rod((-.036,y,0.),(-.018,y,0.),.028,'seal',20)
        for k in range(4):
            x=-.033+.004*k
            rod((x,y,0.),(x+.0018,y,0.),.030,'cold',20)
    parent('face'+n)
    box(0,0,0,.028,.55,.165,'seal',.007)
    box(-.0133,0,0,.0016,.517,.149,'teal',.0006)
    for y in (-.212,.212):
        rod((.012,y,0.),(.045,y,0.),.021,'silver',20)
    for s in (-1,1):
        box(-.0143,0,s*.067,.00045,.464,.0034,'white')
        for a in (-1,1):
            rod((-.0147,s*.245,a*.052),(-.0141,s*.245,a*.052),.006,'silver',12)
        for p in range(5):
            box(-.0147,s*(.197+.008*p),0,.0015,.003,.075,'seal',.0005)
    label('PUSH',(-.0149,-.049,0.),.093,'white',(pi/2,0,-pi/2))
    # Stencilled open hand next to the instruction, facing the approach.
    box(-.0149,.126,-.014,.001,.059,.049,'white')
    box(-.0149,.126,-.04,.001,.041,.015,'white')
    for i,h in enumerate([.028,.045,.054,.041]):
        y=.150-i*.016
        box(-.0149,y,h/2,.001,.011,h,'white')
        rod((-.0154,y,h),(-.0144,y,h),.0055,'white',12)
    rod((-.0148,.104,-.022),(-.0148,.077,.006),.0065,'white',10)
    parent('post'+n)
    rod((0,-1.07,.01),(0,-1.07,.935),.038,'iron',20)
    for z in [.11,.818]:
        rod((0,-1.07,z),(0,-1.07,z+.06),.043,'silver',20)
    rod((0,-1.07,1.056),(0,-1.07,1.105),.046,'teal',20)
    rod((0,-1.07,1.105),(0,-1.07,1.129),.032,'lamp',20)

parent('pool')
for k in range(80):
    a=2*pi*k/80
    for r,w,c in [(1,.034,'violet'),(.917,.028,'white')]:
        if r<1 and k%5==0:continue
        box(cos(a)*r,sin(a)*r,.00168,w,.074,.0004,c,angle=a)
label('UV',(0,0,.002),.69,'violet')
parent('power')
box(0,0,.68,1.34,.105,1.06,'teal',.014)
box(0,-.065,.67,1.266,.068,.968,'seal',.009)
for i in range(5):
    x=i*.234-.468
    rod((x,-.135,.31),(x,-.135,1.10),.022,'violet',20)
    for z in [.272,1.1]:
        rod((x,-.135,z),(x,-.135,z+.04),.033,'silver',16)
for i in range(6):
    box(0,-.173,.29+i*.161,1.21,.021,.018,'iron',.002)
box(0,-.036,1.247,1.35,.137,.18,'teal',.012)
label('ULTRAVIOLET',(0,-.110,1.247),.133,'white',(pi/2,0.,0.))

parent('skyline')
for back in [0,1,2]:
    for side in [-1,1]:
        for k in range(13+back*3):
            x=-35+k*(6.7+back*.79)+rng.uniform(-.65,.65)
            y=side*(rng.uniform(11,19)+back*14)
            w=rng.uniform(4,6.4)
            height=rng.uniform(-4,6)+back*4
            if back==0 and -8<x<24:
                height=min(height,rng.uniform(-2.,2.8))
            mat=rng.choice(['shadow','concrete','tarmac','primer','teal']) if back<2 else 'shadow'
            box(x,y,height-18,w,6.45,36,mat)
            box(x,y,height+.02,w+.20,6.60,.32,'iron')
            box(x+.8,y,height+.56,w*.38,2.2,1.06,'cold')
            if k%5==0:
                rod((x,y,height),(x,y,height+5.),.043,'iron')
                for j in range(4):
                    rod((x-.7,y,height+3.+j*.43),(x+.7,y,height+3.+j*.43),.02,'iron')
                rod((x,y,height+4.95),(x,y,height+5.10),.08,'hazard')
            for floor in range(7):
                z=height-1.43-floor*2.85
                for j in range(4):
                    gl=rng.choice(['glass','glass','glass','glass','glass','glass','window','dusk'])
                    box(x+w*(j-1.5)*.225,y-side*3.24,z,.72,.057,1.42,gl)
                if x>12:
                    box(x-w*.5-.014,y,z,.04,5.45,1.4,'glass')
                    for j in range(3):
                        if rng.random()<.28:
                            box(x-w*.5-.04,y+j*1.6-1.6,z,.028,1.,1.34,'window')
for x in (36,54,73):
    for j in range(6):
        y=(j-2.5)*6.61
        z=rng.uniform(1.,12.)+(x-36)*.32
        box(x,y,z-17,6.,6.,34.,'shadow')
        box(x,y,z,6.18,6.18,.33,'iron')
        for k in range(7):
            for l in range(3):
                box(x-3.017,y+1.66*(l-1),z-k*2.7-1.7,.04,.95,1.37,
                    rng.choice(['window','dusk','glass','glass','glass','glass','glass']))
for s in [-1,1]:
    y=5.7*s
    box(6,y,-3.16,29,4.7,3.8,'concrete',.032)
    box(6,y,-1.25,29.20,4.89,.14,'tarmac',.012)
    box(6,y-2.34*s,-1.1,29.18,.17,.44,'iron',.014)
    for i in range(5):
        x=-4.+i*5.64
        box(x,y,-.59,2.56,1.84,1.20,'teal',.033)
        box(x,y-s*.931,-.62,2.08,.061,.92,'seal',.009)
        for j in range(12):
            box(x,y-s*.982,-1.+.069*j,2.04,.083,.019,'cold')
        for d in [-.6,.6]:
            rod((x+d,y,.01),(x+d,y,.08),.502,'seal',32)
            rod((x+d,y,.08),(x+d,y,.14),.146,'silver',20)
            for k in range(8):
                a=pi*k/8
                box(x+d,y,.094,.981,.017,.013,'cold',angle=a)
        rod((x-1.92,y+s*.5,-1.22),(x-1.92,y+s*.5,1.49),.14,'silver',20)
        rod((x-1.92,y+s*.5,1.30),(x-1.92,y+s*.5,1.49),.22,'iron',20)
    for h in (0,.33,.66):
        rod((-8,y+s*(1.31+h),-.81),(20,y+s*(1.31+h),-.81),.145,'copper',20)
    for a in (0,.29,.60):
        for k in range(31):
            def point(i):
                return (-6.+i*.8,s*(4.4+a),3.8-.98*sin(i*pi/31.)+a)
            rod(point(k),point(k+1),.012,'seal',6)
    for x in [-6.1,18.8]:
        rod((x,4.83*s,-1.2),(x,4.83*s,4.62),.091,'iron',16)
        box(x,4.7*s,3.71,.13,1.21,.186,'primer',.009)


# Galvanised deck and abraded construction materials. Tile in world metres.
def weather(name, c, style="grain", N=256):
    import numpy as np
    import zlib
    import struct

    seed = sum((i + 1) * ord(a) for i, a in enumerate(name))
    rng = np.random.default_rng(seed)

    def lattice(nx, ny):
        p = rng.uniform(-1.0, 1.0, (ny, nx))
        x, y = np.meshgrid(np.arange(N) * nx / N, np.arange(N) * ny / N)
        u = x.astype(int)
        v = y.astype(int)
        tx = x - u
        ty = y - v
        tx *= tx * (3 - 2 * tx)
        ty *= ty * (3 - 2 * ty)
        lo = p[v, u] * (1.0 - tx) + p[v, (u + 1) % nx] * tx
        hi = p[(v + 1) % ny, u] * (1.0 - tx) + p[(v + 1) % ny, (u + 1) % nx] * tx
        return lo * (1.0 - ty) + hi * ty

    macro = lattice(4, 4) * 0.53 + lattice(12, 12) * 0.27 + lattice(34, 34) * 0.16
    grain = rng.normal(0, 1, (N, N))
    if style == "deck":
        k=.88+.34*macro+.12*lattice(128,128)+.10*grain
        u,v=np.meshgrid(np.arange(N),np.arange(N))
        k[(u+2*v)%23<2]*=1.12
        k[rng.uniform(0,1,(N,N))>.975]*=.66
    elif style == "steel":
        k = 0.80 + 0.14 * macro + 0.15 * lattice(9, 265) + 0.045 * grain
        k[rng.uniform(0, 1, (N, N)) > 0.997] *= 0.30
    else:
        k = 0.91 + 0.35 * macro + 0.15 * lattice(88, 88) + 0.115 * grain
        k[rng.uniform(0, 1, (N, N)) > 0.99] *= 0.48
    rgb = np.clip(k[:, :, None] * np.array(c)[None, None, :], 0.001, 1.0)
    rgb = np.where(rgb < 0.0031308, 12.92 * rgb, 1.055 * rgb ** (1 / 2.4) - 0.055)
    image = (rgb * 255 + 0.5).astype("u1")

    def chunk(tag, buf):
        return (
            struct.pack(">I", len(buf))
            + tag
            + buf
            + struct.pack(">I", zlib.crc32(tag + buf))
        )

    folder = Path(__file__).resolve().parent / "textures"
    folder.mkdir(exist_ok=True)
    target = folder / (name + ".png")
    target.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 2, 0, 0, 0))
        + chunk(
            b"IDAT", zlib.compress(b"".join(b"\0" + row.tobytes() for row in image), 8)
        )
        + chunk(b"IEND", b"")
    )
    m = colors[name]
    nodes = m.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(target))
    m.node_tree.links.new(
        tex.outputs["Color"], nodes.get("Principled BSDF").inputs["Base Color"]
    )

scale={"cold":.82,"slate":.73,"tarmac":1.22,"concrete":1.81,"iron":.38,
       "silver":.32,"plaster":1.21,"teal":.83,"corn":.69,"shadow":1.64}
for code in scale:
    hue=tuple(colors[code].diffuse_color[:3])
    style=("deck" if code in ("slate","cold") else
           "steel" if code in ("iron","silver") else "grain")
    weather(code,hue,style)
def save_scene(filename, root, scale, smooth=()):
    for (group, c, r), (verts, faces) in geometry.items():
        mesh = bpy.data.meshes.new(group + "Geo")
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        if c in scale:
            uv = mesh.uv_layers.new(name="st")
            w = scale[c]
            for f in mesh.polygons:
                n = f.normal
                i, j = max(
                    ((1, 2), (0, 2), (0, 1)), key=lambda p: abs(n[3 - p[0] - p[1]])
                )
                for k in f.loop_indices:
                    co = mesh.vertices[mesh.loops[k].vertex_index].co
                    uv.data[k].uv = (co[i] / w, co[j] / w)
        if group in smooth:
            for face in mesh.polygons:
                face.use_smooth = True
        obj = bpy.data.objects.new(c + "_finish", mesh)
        scene.collection.objects.link(obj)
        obj.parent = parents[group]
        obj.data.materials.append(colors[c])
        if r:
            bevel = obj.modifiers.new("Fillet", "BEVEL")
            bevel.width = r
            bevel.segments = 2
            bevel.harden_normals = True
            obj.modifiers.new("Normals", "WEIGHTED_NORMAL")
    out = Path(__file__).resolve().parent / filename
    bpy.ops.wm.usd_export(
        filepath=str(out),
        export_animation=False,
        export_materials=True,
        generate_preview_surface=True,
        export_textures=False,
        relative_paths=True,
        root_prim_path="/" + root,
    )
    print("BLENDER_ASSET", out, len(scene.objects), out.stat().st_size)
save_scene('roof.usdc','Bridge',scale)

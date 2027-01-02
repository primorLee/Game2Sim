"""Original tabletop props. Blender 4.5, --background --factory-startup --python."""
from pathlib import Path
import math as m
import random
import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(82)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
palette={}
group=None


def paint(name,color,metal=0,rough=.48):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs['Base Color'].default_value=(*color,1.)
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Roughness'].default_value=rough
    mat.diffuse_color=(*color,1.)
    palette[name]=mat


paint('charcoal',(.020,.028,.026),.45,.37)
paint('ceramic',(.87,.76,.56),.18,.28)
paint('brass',(.65,.35,.083),.82,.25)
paint('steel',(.35,.42,.43),.76,.34)
paint('salt',(.55,.156,.027),.32,.38)
paint('ice',(.017,.183,.26),.38,.34)
paint('teal',(.022,.099,.10),.38,.32)
paint('ink',(.02,.013,.006))
paint('burl',(.15,.052,.017))
paint('trim',(.51,.27,.095))
paint('alpine',(.35,.78,.83),.12,.26)
paint('red',(.61,.03,.016),.15,.3)
paint('berry',(.48,.006,.028),0,.24)
paint('wine',(.24,.003,.024),0,.29)
paint('bloom',(.088,.043,.126),0,.35)
paint('grass',(.153,.26,.022))
paint('leaf',(.028,.138,.022))
paint('peel',(.89,.178,.006))
paint('ochre',(.68,.074,.006))
paint('monster',(.252,.019,.175),0,.4)
paint('marbled',(.64,.24,.35))
paint('steak',(.56,.052,.03))
paint('fat',(.953,.51,.33))


def root(name):
    global group
    group=bpy.data.objects.new(name,None)
    scene.collection.objects.link(group)


def done(mat,name='detail',smooth=False):
    ob=bpy.context.object
    ob.parent=group
    ob.name=name
    ob.data.materials.append(palette[mat])
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth=True
    return ob


def box(pos,size,mat,r=.0005,turn=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
    ob=done(mat,mat+'_panel')
    ob.dimensions=Vector(size)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.rotation_euler.z=turn
    if r:
        b=ob.modifiers.new('Rolled edges','BEVEL')
        b.segments=3
        b.width=min(r,min(size)*.43)
        b.harden_normals=True
        ob.modifiers.new('Normals','WEIGHTED_NORMAL')
    return ob


def disk(pos,r,h,mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=r,depth=h,location=pos)
    ob=done(mat,'turned_'+mat)
    b=ob.modifiers.new('Chamfer','BEVEL')
    b.width=min(h*.18,.0006)
    b.segments=3
    ob.modifiers.new('Normals','WEIGHTED_NORMAL')
    return ob


def fruit(pos,scale,mat,angle=0,tilt=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=9,radius=1,location=pos)
    ob=done(mat,mat,smooth=True)
    ob.scale=scale
    ob.rotation_euler=(tilt,0,angle)
    return ob


def text(label,xyz,size,mat='ceramic',face=False):
    bpy.ops.object.text_add(location=xyz,rotation=(m.pi/2 if face else 0,0,0))
    a=bpy.context.object.data
    a.body=label
    a.size=size
    a.extrude=.00008
    a.align_x='CENTER'
    a.align_y='CENTER'
    a.resolution_u=3
    bpy.ops.object.convert(target='MESH')
    return done(mat,'stamp')


root('bench')
for tag,x,y,length,num in [('salt',.368,.0325,.23,2),('ice',.502,.032,.345,3)]:
    trim='brass' if tag=='salt' else 'steel'
    highlight='ceramic' if tag=='salt' else 'alpine'
    box((x,y,.004),(.108,length-.009,.008),'charcoal',.003)
    box((x,y,.021),(.114,length,.030),tag,.004)
    box((x,y,.035),(.113,length-.001,.006),trim,.002)
    box((x,y,.037),(.107,length-.004,.002),'charcoal')
    front=y-length/2
    for sign in (-1,1):
        box((x+.054*sign,y,.041),(.006,length,.010),tag,.0016)
        box((x+.054*sign,y,.0461),(.002,length-.01,.0003),trim)
        box((x,y+sign*(length/2-.002),.041),(.104,.004,.010),tag,.001)
        for t in (-1,1):
            disk((x+sign*.054,y+t*(length/2-.007),.046),.002,.001,trim)
    for j in range(num):
        cy=front+.0575+j*.115
        if j:
            box((x,cy-.0575,.040),(.10,.004,.004),trim)
        box((x,cy,.038),(.076,.081,.0006),trim,.002)
        box((x,cy,.0383),(.072,.077,.0007),tag,.002)
        box((x,cy,.0385),(.064,.069,.0008),'charcoal',.002)
        for d in (-1,1):
            box((x+d*.044,cy,.0384),(.0015,.037,.0008),highlight)
        text(str(j+1),(x,cy,.039),.024,highlight)
    box((x,front-.0004,.020),(.089,.001,.018),'charcoal',.0005)
    text('SALT    /    25%' if tag=='salt' else 'ICE    /    50%',(x,front-.001,.020),.010,highlight,True)
    for sign in (-1,1):
        box((x+sign*.048,front-.0004,.022),(.003,.001,.020),trim)
    # An engraved nameplate readable from the working camera.
    box((x,front-.016,.003),(.102,.025,.005),tag,.002)
    text('SALT   1/4' if tag=='salt' else 'ICE   1/2',(x,front-.016,.00555),.013,highlight)
# Five unsealed caddies on the preparation board.
for i in range(5):
    x=.312+.07*i
    box((x,-.238,.0104),(.056,.07,.0005),'trim',.0002)
    box((x,-.238,.0106),(.054,.068,.0005),'burl',.0002)
    disk((x,-.287,.0109),.009,.001,'brass')
    text(str(i+1),(x,-.287,.0116),.012,'ink')
for y in [-.297,-.179]:
    box((.451,y,.0107),(.383,.001,.0007),'brass')
for z,r,h,tag in [(.008,.043,.016,'charcoal'),(.018,.041,.007,'brass'),
                   (.025,.039,.010,'teal'),(.0315,.033,.005,'steel'),(.034,.029,.001,'charcoal')]:
    disk((.624,.052,z),r,h,tag)
for i in range(8):
    t=m.pi*i/4
    disk((.624+.036*m.cos(t),.052+.036*m.sin(t),.0299),.0018,.001,'brass')
root('button')
disk((0,0,0),.026,.012,'red')
disk((0,0,.0061),.0215,.0005,'brass')
disk((0,0,.0064),.0205,.00045,'red')
text('GO',(0,0,.0068),.016)
for name,color in [('meat','steak'),('monster','monster'),('berries','berry'),('carrot','peel'),('pumpkin','ochre')]:
    root(name)
    box((0,0,-.006),(.041,.037,.036),'steel',.0026)
    box((0,0,-.004),(.042,.038,.030),'teal',.002)
    box((0,0,-.018),(.042,.038,.002),'brass')
    box((0,0,.009),(.042,.038,.003),'brass')
    for sign in (-1,1):
        box((0,.0188*sign,-.004),(.030,.0005,.021),'charcoal')
        for j in range(-3,4):
            box((j*.0037,.01905*sign,-.004),(.001,.00025,.017),'steel')
        box((.0209*sign,0,-.004),(.0005,.025,.016),color)
    box((0,0,.011),(.040,.036,.003),'ceramic',.0014)
    if name=='berries':
        for i in range(13):
            a=2*m.pi*i/13
            r=.012 if i%2 else .009
            x,y=r*m.cos(a),r*m.sin(a)
            z=.016+random.uniform(0,.003)
            fruit((x,y,z),(.0048,.0046,.005),random.choice(['berry','wine','berry','bloom']))
            disk((x,y,z+.0049),.0008,.00025,'wine')
        fruit((0,0,.0185),(.006,.006,.006),'berry')
        for i in range(3):fruit((.003,.006,.022),(.002,.007,.001),'leaf',i,tilt=.19)
    elif name=='pumpkin':
        for i in range(11):
            a=i*2*m.pi/11
            fruit((.0085*m.cos(a),.0085*m.sin(a),.017),(.0078,.005,.007),'peel' if i%4 else 'ochre',a)
        disk((0,0,.022),.0024,.007,'grass')
        fruit((.002,0,.021),(.003,.009,.001),'leaf',1.2)
    elif name=='carrot':
        for i in (-1,0,1):
            x=i*.009
            bpy.ops.mesh.primitive_cone_add(vertices=20,radius1=.001,radius2=.0049,depth=.025,
                location=(x,-.001,.017),rotation=(-m.pi/2,.03,-.16))
            done('peel' if i else 'ochre',name,True)
            for j in [-1,0,1]:
                fruit((x+.001+j*.0016,.013,.018),(.00105,.004,.0015),'grass' if j else 'leaf',j*.38,.25)
    else:
        rim='fat' if name=='meat' else 'marbled'
        for i in [-1,0,1]:
            fruit((0,i*.009,.016),(.017,.006,.006),rim,-.16)
            fruit((0,i*.009,.0176),(.015,.005,.006),color,-.16)
            for j in range(-1,2):
                fruit((.007*j,i*.009-.001*j,.0232),(.00045,.003,.00035),rim,.3*j+.4)
dest=Path(__file__).resolve().parent/'station.usdc'
bpy.ops.wm.usd_export(filepath=str(dest),export_animation=False,export_materials=True,
                      generate_preview_surface=True,export_textures=False,root_prim_path='/Station')
print(dest,len(scene.objects),dest.stat().st_size)

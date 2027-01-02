"""Pinewood clearing. All distances in mm. Geometry is visual and never contacted."""
from math import cos,sin,pi
from pathlib import Path
from random import Random
from env.workshop import mm,vec

ART=Path(__file__).with_name('art4')

def _scenery(l):
    for name,emit in [('meadow',.22),('horizon',.67)]:
        path=(ART/(name+'.png')).resolve().as_posix()
        l.assets[name]=(f'<texture name="{name}" type="2d" file="{path}"/>'
                        f'<material name="{name}" texture="{name}" specular=".01" shininess=".01" emission="{emit}"/>')
    l.sticker((310,0,-.065),5000,5000,'meadow')
    n=128
    verts=[];uv=[];idx=[]
    for i in range(n+1):
        a=2*pi*(i/n-.50)
        for z,v in ((-145,1),(2205,0)):
            verts.extend((-2600*cos(a),2600*sin(a),z))
            uv.extend((i/n,v))
        j=i*2
        if i<n:idx.extend((j,j+2,j+3,j,j+3,j+1))
    l.assets['sylvan']=f'<mesh name="sylvan" vertex="{mm(verts)}" texcoord="{vec(uv)}" face="{vec(idx)}" inertia="shell"/>'
    l.geom((310,0,0),'horizon','type="mesh" mesh="sylvan"')

def _tree_line(l):
    """Continuous belt of distant saplings concealing the terrain boundary."""
    rng=Random(948)
    for band,col in enumerate(('35524a','344935','1d3e32')):
        verts=[];idx=[]
        n=174
        for i in range(n):
            a=2*pi*(i+rng.uniform(-.36,.36))/n
            r=2330-band*92+rng.uniform(-17,17)
            x,y=310+r*cos(a),r*sin(a)
            h=rng.uniform(162,298)-band*45+32*sin(a*8)
            for step in range(3):
                k=len(verts)//3
                for j in range(6):
                    b=j*2*pi/6+step*.56
                    w=rng.uniform(66,90)*(1-.24*step)
                    verts.extend((x+w*cos(b),y+w*sin(b),h*step*.228-9+rng.uniform(-9,9)))
                    idx.extend((k+j,k+(j+1)%6,k+6))
                verts.extend((x,y,h*(.57+.215*step)))
        name='grove'+str(band)
        l.assets[name]=f'<mesh name="{name}" vertex="{mm(verts)}" face="{vec(idx)}" inertia="shell" smoothnormal="false"/>'
        l.geom((0,0,0),col,f'type="mesh" mesh="{name}"')

def _oval(l,x,y,z,rx,ry,rz,c):
    l.geom((x,y,z),c,'type="ellipsoid" size="'+mm((rx,ry,rz))+'"')

def _fan(l,center,h,r,k,col,rng):
    """Needle clusters with a ragged line of boughs beneath each whorl."""
    name='whorl'+str(k)
    if name not in l.assets:
        pts=[];idx=[]
        n=32
        for i in range(n):
            a=2*pi*i/n
            v=r*rng.uniform(.83,1.06)*(1 if i%2 else .67)
            z=h*(rng.uniform(.0,.15) if i%2 else rng.uniform(.20,.29))
            pts.extend((v*cos(a),v*sin(a),z))
            j=(i+1)%n
            idx.extend((i,j,n,j,i,n+1))
        pts.extend((0,0,h,0,0,.20*h))
        l.assets[name]=f'<mesh name="{name}" vertex="{mm(pts)}" face="{vec(idx)}" inertia="shell" smoothnormal="false"/>'
    l.geom(center,col,f'type="mesh" mesh="{name}"',f'euler="0 0 {rng.uniform(-pi,pi)}"')

def _pine(l,x,y,h,palette,rng):
    z0=.17*h
    l.cyl((x,y,h*.25),h*.036,h*.51,'684022')
    colors=[('193b32','19473c','21523e','326047','42784c','628a45'),
            ('193636','1e4442','24504b','285956','376655','4f8063'),
            ('253d31','314b32','3e5935','566e35','6b813b','899d4f')]
    for j,c in enumerate(colors[palette]):
        _fan(l,(x,y,z0+j*h*.112),h*(.43-.031*j),h*(.238-.030*j),h*10+j,c,rng)

def _groundcover(l,rng):
    # Batch the leaves by shade. Each blade is a closed four-sided spear.
    batches={c:([],[]) for c in ('44672c','668733','79943c','9eaa4b','668649','345b34')}
    patches=[(-130,-245),(-122,341),(33,-435),(40,230),(188,693),(464,718),(607,606),
             (801,274),(806,116),(847,-145),(904,-310),(684,-515),(527,-613),(237,-736),
             (45,-570),(71,-198),(-87,-515),(-78,711),(-161,71),(-166,132)]
    for x,y in patches:
        if x<140:continue
        for i in range(rng.randrange(4,11)):
            u,v=x+rng.uniform(-29,29),y+rng.uniform(-26,26)
            scale=rng.uniform(.44,1.24)
            for j in range(9):
                a=rng.uniform(0,2*pi)
                verts,idx=batches[rng.choice(tuple(batches))]
                k=len(verts)//3
                h=rng.uniform(7,31)*scale
                r=rng.uniform(3,13)*scale
                dx,dy=cos(a)*r,sin(a)*r
                px,py=sin(a)*2.7*scale,-cos(a)*2.7*scale
                verts.extend((u,v,-1,u+px+dx*.37,v+py+dy*.37,h*.40,
                              u-px+dx*.37,v-py+dy*.37,h*.40,
                              u+dx,v+dy,h,u+dx*.15,v+dy*.15,h*.48))
                idx.extend(k+m for m in (0,1,2,1,3,2,0,4,1,0,2,4,1,4,3,3,4,2))
    for col,(verts,idx) in batches.items():
        name='blades'+col
        l.assets[name]=f'<mesh name="{name}" vertex="{mm(verts)}" face="{vec(idx)}" inertia="shell" smoothnormal="false"/>'
        l.geom((0,0,0),col,f'type="mesh" mesh="{name}"')
    for x,y in patches:
        if x<140:continue
        for i in range(4):
            r=rng.uniform(3,14)
            if not i:r*=1.6
            u,v=x+rng.uniform(-29,29),y+rng.uniform(-17,17)
            _oval(l,u,v,.13*r,r,r*.81,r*.53,rng.choice(('777568','a29a84','696d66','96917e')))
            if i==0:_oval(l,u-2,v-2,.44*r,.92*r,.65*r,.26*r,'677637')

def landscape(l):
    """Low-angle panoramic forest, with an open approach on the +X side."""
    _scenery(l)
    _tree_line(l)
    rng=Random(4096)
    for i in range(62):
        a=rng.uniform(-1.47,1.64)
        r=rng.uniform(920,1475)
        x=310-r*cos(a)
        y=r*sin(a)
        if x>-760 and abs(y)<1150:continue
        h=rng.choice((168,207,232,272,309,357,403))
        _pine(l,x,y,h,rng.choice((0,1,1)),rng)
    for x,y,h in [(-167,-752,404),(-71,-640,220),(-128,-529,269),(-217,-392,320),
                  (-287,-261,387),(-316,-180,209),(-380,9,191),(-336,146,330),
                  (-244,321,264),(-210,402,208),(-282,459,368),(-136,587,228),
                  (-78,711,344),(43,744,258),(210,823,242),(392,736,195),
                  (559,743,309),(679,675,327),(860,512,347),(912,206,267),
                  (75,-787,313),(220,-815,263),(301,-766,175),(449,-807,309),
                  (705,-642,184),(759,-525,156)]:
        if x>-760 and abs(y)<1150:continue
        _pine(l,x,y,h,rng.choice((0,1,2,0)),rng)
        for a in (0,1.97,3.76):
            l.rod((x,y,h*.108),(x+h*.076*cos(a),y+h*.076*sin(a),1),h*.014,'69402b')
    _groundcover(l,rng)
    for x,y,h in [(27,-331,29),(69,483,33),(634,-518,26),(781,320,37),(462,684,26)]:
        if x<140:continue
        l.cyl((x,y,h/2),h*.79,h,'684631')
        for j in range(9):
            a=2*pi*j/9
            l.rod((x+h*.83*cos(a),y+h*.83*sin(a),1),(x+h*.65*cos(a),y+h*.65*sin(a),h*.83),h*.115,'76543b' if j%2 else '593922')
        for j,col in enumerate(('d6a261','ad7341','c89158','e4b87e','9f663c')):
            l.cyl((x+j*.18,y,h+j*.14),h*(.68-.14*j),.38,col)
    for x,y in [(-45,-306),(43,346),(59,-487),(-24,578),(72,-180),(271,674),(774,-186),(709,522),(567,-523)]:
        if x<140:continue
        for dx,dy,h in [(0,0,18),(11,6,11),(-12,-5,14)]:
            u,v=x+dx,y+dy
            l.cyl((u,v,h*.37),h*.14,h*.74,'ebd095')
            _oval(l,u,v,h*.71,h*.44,h*.44,h*.153,'f8da98')
            _oval(l,u,v,h*.79,h*.46,h*.46,h*.245,rng.choice(('b95324','d86d26','c74922')))
            for a in (0,2.1,4.2):
                _oval(l,u+h*.25*cos(a),v+h*.25*sin(a),h*.998,h*.058,h*.058,h*.038,'ffe6b2')

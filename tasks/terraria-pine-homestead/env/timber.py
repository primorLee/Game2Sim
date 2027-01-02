"""Woodland cabin joinery. Visuals only, with each part drawn from its own bottom centre in mm."""
from math import atan, sqrt
from env.workshop import rgb


def _materials(l):
    if 'cedar_a' in l.assets:
        return
    for name, tint in [('cedar_a','d7955d'),('cedar_b','e6a664'),('cedar_c','c48151'),
                       ('cedar_d','ffcb85'),('cedar_end','f0b572'),('cedar_trim','845035'),
                       ('tile_a','50ab97'),('tile_b','368777'),('tile_c','469b85')]:
        emit=.14 if name.startswith('tile') else .07
        l.assets[name]=(f'<material name="{name}" texture="plywood" rgba="{rgb(tint)} 1" emission="{emit}" '
                        'specular=".14" shininess=".25"/>')


def _base(l,i):
    # The stock is picked by its narrow waist. Leave the finger channels visible.
    V,B,C=l.bevel,l.box,l.cyl
    V((0,0,16),(47,28,31.6),'cedar_trim',2,.8)
    # Recessed ventilation grilles beneath the finger cut-outs.
    B((0,0,2),(44,65,3.5),'433732')
    for y in (-26,-20,20,26):
        B((0,y,4),(44,4,1.6),'b47645')
    B((0,0,30),(45,27.8,4),'cedar_d')
    for s in (-1,1):
        x=s*65.5
        V((x,0,14.5),(87,64,28.8),'walnut',2,.9)
        for j in range(3):
            V((x,(j-1)*21.2,30),(86.9,20.8,3.9),
              ('cedar_d','oak','cedar_b','cedar_d')[(i+2*s+j)%4],.9,.4)
        for y in (-23,23):
            C((s*101,y,32),1.15,.35,'523c2b')
    # Mortised oak sill and aged iron tie on the cutaway face.
    V((109,0,16),(3,61,19),'cedar_a',1,.4)
    B((110.7,0,16),(1,41,6),'323b39')
    if i in (1,2,3):
        # Separate pieces of a woven threshold mat are attached to the boards.
        l.sticker((86,0,32.1),60,29,'rug')
    for y in (-17,17):C((111.5,y,16),1.65,.8,'brass',True)


def _rear(l,i):
    B,V,C=l.box,l.bevel,l.cyl
    wood=('cedar_b','cedar_a','cedar_b','cedar_c')[i]
    def beam(y,w):
        V((0,y,18),(35.8,w,35.8),wood,2.2,1.25)
        B((17.9,y,3.1),(.45,w-2,1.05),'ad7146')
    if i in (0,3):
        beam(0,330)
        B((18.3,0,6 if not i else 28),(3,328,8),'cedar_trim')
        for y in (-95,95):
            V((21,y,31 if not i else 5),(13,85,7),'cedar_d',1.3,.7)
        if i==3:
            # Small mountain chevron above the centre of the doorway.
            B((19,0,18),(4,66,17),'cedar_trim')
            B((21.3,0,18),(1,62,14),'205049')
            for s in (-1,1):
                l.rod((22,0,23),(22,s*14,14),1.05,'e7c780')
                C((22,s*26,18),1.35,1,'brass',True)
    else:
        beam(0,120)
        for s in (-1,1):
            y=95*s
            beam(147.5*s,35)
            # Glazed openings: the forest behind the build is visible through both panes.
            B((10,y,18),(1,70,35.8),'glass')
            for t in (-1,1):
                B((14,y+t*33,18),(11,5,35.8),'cedar_d')
                B((18.2,y+t*41.7,18),(3,11,35.6),'276156')
                B((20.2,y+t*41.7,8 if i==1 else 28),(1,12,4),'498576')
            B((15,y,18),(6,3.4,35.8),'cedar_d')
            B((15,y,34.8 if i==1 else 1.2),(7,65,2.3),'cedar_d')
    for s in (-1,1):
        V((18,s*155,18),(5,14,35.8),'cedar_trim',1,.5)
        C((21,s*155,18),1.9,1.5,'brass',True)


def _side(l,i,s):
    B,V,C=l.box,l.bevel,l.cyl
    wood=('cedar_c','cedar_b','cedar_a','cedar_b')[i]
    V((0,0,18),(160,43,35.85),wood,3,1.8)
    # The ends are visible from the main camera. Show the end grain, tie and square peg.
    V((79.7,0,18),(1.6,38,30.5),'cedar_end',.7,.4)
    B((80.75,0,18),(1,11,12),'cedar_trim')
    B((81.5,0,18),(1.3,7.3,7.5),'brass','euler=".785398 0 0"')
    C((82.2,0,18),1.4,.7,'554631',True)
    for x in (-66,66):
        B((x,s*21.7,18),(13,2,35.5),'cedar_trim')
        B((x,s*23,18),(7,1.3,35.4),'2d3934')
        l.rod((x,s*23.5,18),(x,s*24.7,18),1.65,'d5a265')
    if i==0 or i==3:
        B((0,-s*21.5,5 if i==0 else 30),(159,5,8),'cedar_trim')
    # Chamfered corners meet the rear beam.
    V((-83,0,18),(8,40,33),'walnut',2,.7)


def _roof(l,i):
    B,V=l.box,l.bevel
    # Three long shingled roof beams; offset lines of overlap catch directional light.
    # The ridge and sloping eaves stay below the physical stack pitch.
    edge=i-1
    slope=.201*edge
    tilt=f'euler="0 {atan(slope)} 0"'
    stretch=sqrt(1+slope*slope)
    V((0,0,16.8),(30,45,33.5),'cedar_trim',1.8,.7)
    B((0,0,2.1),(71,45,3.8),'4b3829')
    for s in (-1,1):
        B((s*25,0,4.1),(19,43,1.2),'5b9386')
    V((0,0,33.7),(30,44,2.5),'347e72',1,.5)
    for j in (-1,0,1):B((0,10*j,34.9),(21,4,.4),'132d2e')
    for s in (-1,1):
        y=102*s
        deck=21.7 if edge else 30.8
        V((0,y,7),(70,160,13.8),'walnut',1.65,.75)
        B((0,y,deck-3),(71*stretch,160,7),'143f3e',tilt)
        if not edge:
            B((0,y,20),(70,159,14),'cedar_a')
        else:
            B((-17*edge,y,18),(32,159,8),'cedar_a')
            for x,h in [(-27,21.8),(-5,18.1),(17,13.8)]:
                B((edge*x,y,h/2+1),(18,158,h),'cedar_trim')
        for j in range(2):
            x=(-17.6,17.6)[j]
            for k in range(5):
                col=('tile_a','tile_b','tile_c')[(2*i+7*j+3*s*k+k+j*k+s)%3]
                B((x,y+(k-2)*32,deck+2-slope*x),(35*stretch,31,3.6),col,tilt)
        for x in (-35,0,35):
            B((x,y,deck+3-slope*x),(1.8,160,2.2),'519482',tilt)
        B((0,s*181,deck-4),(73*stretch,4.8,11),'cedar_trim',tilt)
        B((0,s*183.6,deck-3),(73*stretch,.9,2.1),'dc9957',tilt)
        if edge:
            l.rod((edge*36.8,s*22,13),(edge*36.8,s*183,13),3.1,'b66b40')
            for f in (41,111,170):
                B((edge*35,s*f,10),(7,4,7),'d09655')
        else:
            B((0,y,33),(9,160,3.7),'539887')
    if i==2:
        B((15.4,0,19),(1.1,35,20),'255444')
        for s in (-1,1):
            l.rod((16.5,0,25),(16.5,s*12,15),1.15,'ffc873')
            l.rod((16.5,0,20),(16.5,s*8,13),.95,'ffc873')


def dress(l,k):
    _materials(l)
    kind,i=k[:-1],int(k[-1])
    if kind=='base':_base(l,i)
    elif kind=='rear':_rear(l,i)
    elif kind in ('left','right'):_side(l,i,-1 if kind=='left' else 1)
    elif kind=='roof':_roof(l,i)
    else:raise ValueError(k)

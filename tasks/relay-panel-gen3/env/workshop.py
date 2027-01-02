"""Procedural laboratory, geometry in millimetres. Separate contact and render shapes."""
from pathlib import Path
from math import cos, sin, pi
from functools import lru_cache
import numpy as np

def vec(items,scale=1):
    return ' '.join(f'{v*scale:.8g}' for v in items)

def mm(p):
    return vec(p,.001)

def rgb(c):
    return vec(bytes.fromhex(c),1/255)

@lru_cache(None)
def rounded(dims,r,bevel):
    """Closed filleted housing. Round corners in plan and roll the top and bottom edges."""
    a,b,h=[d/2 for d in dims]
    verts=[]
    faces=[]
    rings=[(bevel,-h),(bevel*.29,-h+bevel*.29),(0,-h+bevel),
           (0,h-bevel),(.29*bevel,h-.29*bevel),(bevel,h)]
    count=24
    for row,(u,z) in enumerate(rings):
        for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            for j in range(6):
                ang=(i+j/5)*pi/2
                verts.extend([sx*(a-r)+(r-u)*cos(ang),sy*(b-r)+(r-u)*sin(ang),z])
        if row:
            for j in range(count):
                k=(j+1)%count
                x=(row-1)*count
                faces.extend([x+j,x+k,x+j+count,x+k,x+k+count,x+j+count])
    last=(len(rings)-1)*count
    for i in range(1,count-1):
        faces.extend([0,i+1,i,last,last+i,last+i+1])
    return f'vertex="{mm(verts)}" face="{vec(faces)}"'

class Lab:
    def __init__(self):
        self.out=[]
        self.assets={}
        self.mesh={}
        self.assets['glass']='<material name="glass" rgba=".77 .93 1 .07" specular=".7" shininess=".64"/>'
        for name,color,spec,shine,repeat,emit in [
            ('plywood','ffeace',.12,.28,'1 1',0),('painted_plaster_wall','e8f1f3',.04,.1,'2 2',0),
            ('rubber_tiles','ffffff',.09,.12,'3 3',0),('esd','ffffff',.07,.18,'1 1',0),
            ('resin','ffffff',.17,.25,'1 1',0),('alloy','ffffff',.44,.46,'1 1',0),
            ('pegboard','ffffff',.12,.18,'1 1',0),('plate','ffffff',.32,.4,'1 1',0),
            *[(n,'ffffff',.16,.3,'1 1',.14 if n in ('scope','supply') else 0)
              for n in ['meter','dial','scope','supply','board','badge','nameplate']]]:
            url=(Path(__file__).parent/'materials'/f'{name}.png').resolve().as_posix()
            self.assets[name]=(f'<texture name="{name}" type="2d" file="{url}"/>'
                f'<material name="{name}" texture="{name}" rgba="{rgb(color)} 1" specular="{spec}" '
                f'shininess="{shine}" texrepeat="{repeat}" emission="{emit}"/>')
        for name,col,emit,spec in [('led','53ffe1',.65,.03),('lamp','fff3db',.97,.06),
                ('day','a4c0cf',.76,.01),('signal','ff5124',.39,.14),('steel','aab2ae',.05,.68),
                ('blackmetal','202a32',0,.26),('ceramic','d6d6c6',0,.21)]:
            self.assets[name]=f'<material name="{name}" rgba="{rgb(col)} 1" emission="{emit}" specular="{spec}" shininess=".48"/>'

    def geom(self,pos,col,shape,extra=''):
        if col in self.assets:
            fmt=f'material="{col}"'
        else:
            fmt=f'rgba="{rgb(col)} 1"'
        self.out.append(f'<geom pos="{mm(pos)}" {shape} {fmt} mass="0" contype="0" conaffinity="0" group="2" {extra}/>')

    def box(self,p,d,c,extra=''):
        self.geom(p,c,f'type="box" size="{vec(d,.0005)}"',extra)

    def bevel(self,p,d,c,r=5,b=1.5,extra=''):
        key=(tuple(d),r,b)
        if key not in self.mesh:
            name='casting'+str(len(self.mesh))
            self.mesh[key]=name
            self.assets[name]=f'<mesh name="{name}" {rounded(*key)}/>'
        self.geom(p,c,f'type="mesh" mesh="{self.mesh[key]}"',extra)

    def sticker(self,pos,w,h,name,vertical=False):
        # Front-facing instrument plates or top-mounted labels. U is world +Y.
        key=(w,h,vertical)
        if key not in self.mesh:
            mesh='print'+str(len(self.mesh))
            self.mesh[key]=mesh
            a,z=w/2,h/2
            v=[0,-a,z,0,-a,-z,0,a,-z,0,a,z] if vertical else [-z,-a,0,z,-a,0,z,a,0,-z,a,0]
            self.assets[mesh]=(f'<mesh name="{mesh}" vertex="{mm(v)}" texcoord="0 0  0 1  1 1  1 0" '
                               'face="0 1 2 0 2 3" inertia="shell"/>')
        self.geom(pos,name,f'type="mesh" mesh="{self.mesh[key]}"')

    def cyl(self,p,r,h,c,front=False,extra=''):
        rot='euler="0 1.570796 0"' if front else ''
        self.geom(p,c,f'type="cylinder" size="{mm([r,h/2])}" {rot}',extra)

    def rod(self,p,q,r,c):
        self.out.append(f'<geom type="capsule" fromto="{mm(p)} {mm(q)}" size="{r*.001}" '
                        f'rgba="{rgb(c)} 1" group="2" mass="0" contype="0" conaffinity="0"/>')

    def wire(self,path,r,c,n=13):
        pts=np.array(path,float)
        prev=pts[0]
        for k in range(1,n+1):
            a=pts.copy()
            u=k/n
            while len(a)>1:
                a=a[:-1]*(1-u)+a[1:]*u
            self.rod(prev,a[0],r,c)
            prev=a[0]

    def screw(self,x,y,z,r=3):
        self.cyl((x,y,z),r+.7,.5,'202629')
        self.cyl((x,y,z+.5),r,.8,'steel')
        self.cyl((x,y,z+1),r*.47,.3,'303438')

    def contact(self,p,d,attrs='',cyl=False):
        shape='cylinder' if cyl else 'box'
        self.out.append(f'<geom type="{shape}" pos="{mm(p)}" size="{mm(d)}" rgba="0 0 0 0" {attrs}/>')

    def enclosure(self):
        B=self.box
        C=self.cyl
        V=self.bevel
        # The top lies at -5 mm, under the original mat. Collision thickness is unchanged.
        self.contact((350,0,-38),(1000,1000,33))
        self.contact((445,0,-2.5),(300,421,2.5))
        B((165,0,-32),(1330,2000,54),'plywood')
        B((831,0,-32),(3,2000,53),'a6794e')
        B((445,0,-2.65),(600,842,4.7),'182e31')
        self.sticker((445,0,0),840,600,'esd')
        V((0,0,-2.5),(230,230,5),'alloy',14,1)
        for x in (-92,92):
            for y in (-92,92):
                self.screw(x,y,.35,6)
        for x in (-414,745):
            for y in (-936,936):
                B((x,y,-416),(66,66,726),'343f48')
        B((360,0,-808),(4600,5100,60),'rubber_tiles')
        B((-547,0,600),(48,5100,2880),'painted_plaster_wall')
        B((510,1460,600),(2400,55,2880),'painted_plaster_wall')
        B((510,-1390,600),(2400,55,2880),'painted_plaster_wall')
        B((300,0,1850),(3300,3520,60),'dce3de')
        for x in (-490,820):
            for y in (-981,981):
                B((x,y,-86),(32,32,58),'2d3941')
        B((810,0,-89),(40,1960,65),'39444a')
        for y in [-689,0,689]:
            V((723,y,-320),(190,578,462),'424d52',13,4)
            for j in range(4):
                z=-160-108*j
                B((821,y,z),(14,555,101),'919995')
                B((831,y,z+28),(18,380,17),'212b31')
        # Side daylight window with deep reveals, metal frame and blinds.
        for y,sig in [(-1340,1),(1410,-1)]:
            B((200,y,670),(1730,48,1290),'38484f')
            B((200,y+29*sig,675),(1650,14,1200),'day')
            for j in range(5):
                B((-590+j*395,y+47*sig,675),(18,40,1210),'768384')
            for j in range(22):
                B((200,y+64*sig,1250-j*51),(1650,65,6),'a9b8bc','euler="-.52 0 0"')
            B((220,y+73*sig,62),(1760,160,38),'bcc0b5')
        # Rear tool wall and work light.
        B((-510,0,603),(22,1910,760),'27333b')
        for y in (-630,0,630):
            for row in (-1,1):
                for col in (-1,1):
                    self.sticker((-497,y+col*155,600+row*182),310,364,'pegboard',True)
        for y in (-967,967):
            B((-412,y,483),(44,50,974),'556168')
            B((-410,y,500),(46,6,941),'222a32')
        B((-350,0,986),(330,2000,42),'566067')
        B((-302,0,956),(94,1690,25),'1d272e')
        B((-302,0,940),(81,1662,11),'lamp')
        B((-348,0,274),(314,1900,27),'plywood')
        B((-183,0,274),(17,1900,29),'373e42')
        self.sticker((-495,0,813),360,92,'nameplate',True)
        for j in range(8):
            y=-845+j*64
            col=['b93f22','dc963a','25837f'][j//3]
            self.rod((-458,y,585),(-458,y,750+j%3*30),6,'bcc6c2')
            self.rod((-458,y,515),(-458,y,606),16,col)
            self.rod((-458,y,525),(-458,y,565),17,'212e36')
        B((-459,-620,600),(64,542,22),'17252d')
        for i in range(3):
            y=425+i*158
            for s in (-1,1):
                self.rod((-457,y+s*12,651),(-457,y-s*48,500),10,'393c3b')
                self.rod((-457,y+s*25,586),(-457,y+s*53,478),13,['db542c','286a81','e7a830'][i])
                self.rod((-457,y+s*8,651),(-457,y+s*18,710),8,'b5b6a8')
            C((-447,y,650),17,23,'steel',True)
        for j in range(8):
            y=-778+223*j
            V((-365,y,366),(205,206,145),'2a343a',9,3)
            for k in (-1,1):
                for z in (333,399):
                    V((-260,y+48*k,z),(23,90,58),['6a8384','526771','536974','677779'][j%4],6,2)
                    B((-247,y+48*k,z),(3,58,21),'d7d3b8')
                    for l in range(5):
                        B((-245,y+48*k-22+l*8,z-1),(1,3+(j+l)%5,4),'5e635f')
                    B((-239,y+48*k,z-17),(21,51,6),'202f36')
        # Power trunking, jacks and the three cable ends.
        B((-475,0,123),(82,1760,126),'c3c5bc')
        for y in range(-770,800,116):
            C((-431,y,123),33,10,'373d3c',True)
            for a in (-1,1):
                C((-424,y+11*a,123),5,5,'101d23',True)
        self.instruments()

    def instruments(self):
        B,C,V=self.box,self.cyl,self.bevel
        for y,w,face in [(-485,410,'scope'),(462,287,'supply')]:
            V((-259,y,110),(252,w,215),'ceramic',15,5)
            V((-131,y,110),(19,w-12,201),'303c42',11,4)
            self.sticker((-120,y,110),w-30,181,face,True)
            if face=='scope':
                for j in range(3):
                    for k in range(3):
                        cy=y+77+j*42
                        z=136-k*43
                        C((-108,cy,z),16,22,'273336',True)
                        C((-94,cy,z),13,10,'ced1c6',True)
                        B((-87,cy,z+7),(4,2,9),'4a5350')
                for k in range(4):
                    C((-104,y-148+k*50,23),9,34,'steel',True)
            else:
                for z in [72,144]:
                    C((-101,y+96,z),29,44,'blackmetal',True)
                    C((-78,y+96,z),23,5,'steel',True)
                    B((-74,y+96,z+13),(4,4,14),'1b2020')
                for k,c in enumerate(['bc3620','284739','222832']):
                    C((-105,y-98+k*61,52),12,34,c,True)
        for j,col in enumerate(['b82f15','20252a','be881b']):
            self.wire([(-86,-633+j*50,23),(39,-633+j*50,-7),(-21,-282+j*20,9),(305,-287+j*35,6)],4.5,col,20)
            self.rod((282,-287+j*35,6),(323,-287+j*35,6),7,'20252a')
        for j in range(4):
            V((-261,745,29+j*54),(235,189,48),['a7b7af','27424b'][j%2],8,4)
            B((-142,745,29+j*54),(5,120,19),'e3dfcb')
        self.wire([(-93,364,52),(137,589,0),(156,459,0),(345,497,5),(392,494,6)],4,'ba3a19')
        self.rod((375,494,6),(395,494,6),6,'202a32')
        # A populated circuit board and a grounded soldering station.
        B((445,560,0),(116,177,7),'133c2f')
        self.sticker((445,560,3.6),176,115,'board')
        for j in range(8):
            B((415,486+j*20,7),(16,9,6),'1b2426')
        for j in range(3):
            B((451,516+j*43,8),(28,28,9),'222829')
            for k in [-1,1]:
                for i in range(6):
                    B((440+i*4,516+j*43+k*15,6),(1.9,5,2),'steel')
        for j in range(6):
            C((480,540+j*16,16),6,24,'293648')
            C((480,540+j*16,29),5,2,'steel')
        V((325,345,19),(191,87,38),'223238',7,3)
        for j in range(14):
            B((264+6*j,345,38),(3,74,3),'10181e')
        for x in [270,386]:
            B((x,345,54),(12,56,32),'737d7b')
        self.rod((216,345,78),(324,345,78),7,'a5aca9')
        self.rod((201,345,78),(219,345,78),3,'766451')
        self.rod((311,345,78),(416,345,78),14,'263e49')
        self.rod((313,345,78),(342,345,78),15,'de782f')
        self.wire([(416,345,78),(545,345,55),(435,482,-9),(182,527,0),(-80,459,52)],4.5,'17232a',22)
        # Probes, leads, solder spool and loose fasteners on the work surface.
        for j,c in enumerate(['b13b20','232938']):
            y=-388+j*29
            self.rod((514,y,8),(650,y+15,8),8,c)
            self.rod((486,y-4,8),(518,y,8),3,'b7b7ac')
            self.rod((533,y+2,8),(577,y+7,8),9,'30393b')
            self.wire([(652,y+15,8),(823,y+36,5),(809,-555+j*18,2),(482,-626+j*24,0),(373+j*32,-339,6),(378+j*32,-313,19)],3,c,24)
        for j in range(2):
            self.rod((378+32*j,-333,14),(378+32*j,-311,20),6,'252b30')
        for z,r,h,col in [(1,48,8,'193a4b'),(30,38,53,'steel'),(60,46,7,'193a4b'),(64,16,3,'131e24')]:
            C((298,-511,z),r,h,col)
        for i in range(10):
            C((298,-511,8+5*i),39,1,'606c71')
        for j in range(3):
            y=578+76*j
            C((237,y,58),29,123,['d6d8d5','ac7034','dedad2'][j])
            C((237,y,130),20,25,'232c35')
            C((237,y,60),29.5,56,'dedacc')
            C((237,y,72),30,12,['932d1c','246070','da9d35'][j])
        # Electronics cable harness terminating at the marker dock.
        self.wire([(410,226,20),(206,233,-5),(162,242,12),(110,434,-3),(-90,486,52)],5,'2d3031',22)

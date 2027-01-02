"""Create original faceted rough ore and coal modeled as cast-carrier minerals."""
from pathlib import Path
import random,math
from itertools import product
from PIL import Image
out=Path(__file__).resolve().parents[1]/"env"/"models"
out.mkdir(exist_ok=True)
palette={"steel":(.36,.48,.55),"slate":(.14,.21,.27)}
for kind,base in (("ore",(.53,.32,.18)),("coal",(.16,.19,.21))):
    for i,f in enumerate((.63,.78,.90,1.,1.12,1.30)):
        palette[f"{kind}{i}"]=tuple(min(c*f,1.) for c in base)
(out/"minerals.mtl").write_text("".join(f"newmtl {n}\nKa 0.08 0.08 0.08\nKd {' '.join(map(str,c))}\nKs 0.06 0.06 0.06\nNs 8\n\n" for n,c in palette.items()))
names=list(palette)
im=Image.new("RGB",(len(names)*16,16))
for i,name in enumerate(names):
    im.paste(tuple(round(255*t) for t in palette[name]),(i*16,0,i*16+16,16))
im.save(out/"minerals-palette.png")
for kind in ("ore","coal"):
    rng=random.Random(453 if kind=="ore" else 111)
    data=["mtllib minerals.mtl"]+[f"vt {(i+.5)/len(names):.7f} 0.5" for i in range(len(names))];k=0
    def add(verts,faces,mats):
        global k
        data.extend("v "+" ".join(f"{v:.6f}" for v in t) for t in verts)
        for f,m in zip(faces,mats):data.extend([f"usemtl {m}","f "+" ".join(f"{i+k+1}/{names.index(m)+1}" for i in f)])
        k+=len(verts)
    def rectangle(center,half,material):
        v=[tuple(c+d*h for c,d,h in zip(center,s,half)) for s in product((-1,1),repeat=3)]
        fs=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
        add(v,fs,[material]*len(fs))
    # Axisymmetric cylindrical carrier, easy to release in any yaw.
    n=24; radius=.029
    v=[(radius*math.cos(i*math.tau/n),radius*math.sin(i*math.tau/n),z)
       for z in (-.023,.020) for i in range(n)]
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    fs.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    add(v,fs,["steel","slate"]+["slate"]*n)
    # Irregular rough minerals: two seven/eight-point uneven tapered
    # rings, jagged facet heights and non-uniform radii; no borrowed art.
    for cx,cy,sx,sy,sz,rot in ((-.010,-.008,.013,.011,.015,.4),(.009,.006,.011,.014,.017,1.0),(-.007,.014,.009,.009,.010,.6),(.011,-.014,.010,.009,.012,.1)):
        n=7
        verts=[(cx,cy,-.012)]
        for ring in range(2):
            for i in range(n):
                theta=2*math.pi*i/n+rot+rng.uniform(-.13,.13)+(ring*.20)
                radial=rng.uniform(.74,1.13)*(1 if ring==0 else .70)
                verts.append((cx+sx*radial*math.cos(theta),cy+sy*radial*math.sin(theta),(.018 if ring==0 else .023+sz*.13)+rng.uniform(-.003,.003)))
        verts.append((cx+rng.uniform(-.003,.003),cy+rng.uniform(-.003,.003),.029))
        faces=[]
        for i in range(n):
            j=(i+1)%n;a,b=1+i,1+j;c,d=1+n+i,1+n+j
            faces.extend([(0,b,a),(a,b,d),(a,d,c),(c,d,1+2*n)])
        add(verts,faces,[kind+str(rng.randrange(6)) for _ in faces])
    (out/(kind+".obj")).write_text("\n".join(data)+"\n")

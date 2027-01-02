"""Original procedural diffuse maps and same-geometry UV hood. No source-game assets."""
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont
import numpy as np

root=Path(__file__).resolve().parents[1]/"env"/"materials"/"visual-polish"
root.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(77291);N=512

def field(scale,amplitude):
    v=rng.normal(128,amplitude,(scale,scale)).clip(0,255).astype('uint8')
    return np.asarray(Image.fromarray(v).resize((N,N),Image.Resampling.BICUBIC),dtype=float)-128

def rgb(base,noise):
    a=np.asarray(base,dtype=float)[None,None,:]+noise[:,:,None]
    return Image.fromarray(np.clip(a,0,255).astype('uint8'))

def save(im,name): im.save(root/name,optimize=True)

# Authored pale shop plaster with nonperiodic dust/faint grain and occasional
# tool scuffs. Paint shader remains native TinyRenderer diffuse.
noise=field(8,10)+field(25,5)+field(68,3)+rng.normal(0,2,(N,N))
im=rgb((208,207,197),noise);d=ImageDraw.Draw(im,'RGBA')
for _ in range(100):
    x,y=rng.integers(0,N,2);d.line((int(x),int(y),int(x+rng.integers(-8,8)),int(y+rng.integers(9,32))),fill=(87,83,73,int(rng.integers(8,26))),width=1)
save(im,'wall-plaster.png')

# Original powder-coated cabinet surface: actual speckle and rubbed regions.
im=rgb((191,197,198),field(8,9)+field(52,4)+rng.normal(0,3,(N,N)))
d=ImageDraw.Draw(im,'RGBA')
for _ in range(180):
    x,y=rng.integers(0,N,2);d.line((int(x),int(y),int(x+rng.integers(3,19)),int(y+rng.integers(-2,3))),fill=(252,252,242,int(rng.integers(9,30))),width=1)
save(im,'cabinet-powdercoat.png')

# Original painted sheet-metal hood UV texture, subtle stamped-seam shading,
# restrained wear, not an original-game image. No geometry is added.
im=rgb((91,126,142),field(7,6)+field(29,2)+rng.normal(0,1.8,(N,N)))
d=ImageDraw.Draw(im,'RGBA')
for xx in (50,130,382,462):
    d.line((xx,20,xx,492),fill=(32,49,57,48),width=3)
    d.line((xx+3,20,xx+3,492),fill=(165,186,194,48),width=2)
d.line((22,24,490,24),fill=(33,51,59,58),width=3)
d.line((22,487,490,487),fill=(165,187,190,46),width=2)
for _ in range(65):
    x,y=rng.integers(8,N-8,2);d.line((int(x),int(y),int(x+rng.integers(-5,6)),int(y+rng.integers(2,9))),fill=(202,209,207,int(rng.integers(10,28))),width=1)
save(im,'hood-painted-metal.png')

# Molded polymer housing, with restrained mold witness marks and random
# shallow dust textures. These are texture decals, not added grasp obstacles.
im=rgb((54,61,65),field(8,4)+field(40,3)+rng.normal(0,2,(N,N)))
d=ImageDraw.Draw(im,'RGBA')
for y in (25,487):
    d.line((16,y,496,y),fill=(21,25,27,105),width=2)
    d.line((16,y+2,496,y+2),fill=(132,139,139,55),width=1)
for _ in range(150):
    x,y=rng.integers(0,N,2);d.point((int(x),int(y)),fill=(160,147,117,int(rng.integers(8,34))))
save(im,'housing-polymer.png')

# New/worn filter paper retain the original two visual quality states, with
# similar nominal hues but believable paper grain and dust. No hidden cue.
for name,base in [('filter-paper-clean.png',(179,138,73)),('filter-paper-worn.png',(84,61,39))]:
    im=rgb(base,field(10,6)+field(53,4)+rng.normal(0,4,(N,N)))
    d=ImageDraw.Draw(im,'RGBA')
    for _ in range(240):
        x,y=rng.integers(0,N,2);d.line((int(x),int(y),int(x+1),int(y+rng.integers(1,4))),fill=(25,21,14,int(rng.integers(8,38))),width=1)
    save(im,name)

# Existing literal labels only, no additional scoring, answer, or condition
# information. Pillow's bundled default font is rendered, not distributed.
for text in ('AIR SERVICE','92','48','LID','OLD','TEST','JOB','AIRBOX'):
    # Match the physical top-face aspect (0.70/0.086, 0.12/0.066, or
    # 0.16/0.052) rather than stretching square glyphs over narrow plaques.
    W,H=(1024,128) if text=='AIR SERVICE' else (512,282) if text in ('92','48') else (768,250)
    im=Image.new('RGB',(W,H),(30,39,45));d=ImageDraw.Draw(im)
    pad=max(8,H//16)
    d.rounded_rectangle((pad,pad,W-pad-1,H-pad-1),radius=pad,outline=(114,139,146),width=max(3,H//32))
    size=int(H*.73)
    font=ImageFont.load_default(size=size)
    bb=d.textbbox((0,0),text,font=font)
    while bb[2]-bb[0]>W*.85 or bb[3]-bb[1]>H*.70:
        size-=2;font=ImageFont.load_default(size=size);bb=d.textbbox((0,0),text,font=font)
    x=(W-(bb[2]-bb[0]))/2-bb[0];y=(H-(bb[3]-bb[1]))/2-bb[1]
    d.text((x,y),text,font=font,fill=(235,241,231))
    save(im,'label-'+text.lower().replace(' ','-')+'.png')

# Exactly the prior procedural hood vertices/triangles, using a UV-enabled OBJ
# instead of the raw mesh API. Explicit normals are derived from same faces.
sec=[(-.85,.76,.45,.48),(-.93,.78,.57,.61),(-1.01,.80,.71,.76),(-1.08,.76,.81,.87)]
verts=[];faces=[]
for y,w,z0,z1 in sec:
    for j in range(13):
        a=math.pi*j/12;verts.append((w*math.cos(a),y,z0+(z1-z0)*math.sin(a)))
for k in range(len(sec)-1):
    for j in range(12):
        a=k*13+j;b=a+13;faces.extend(((a,a+1,b),(a+1,b+1,b)))
v=np.asarray(verts);normal=np.zeros_like(v)
for f in faces:
    q=np.cross(v[f[1]]-v[f[0]],v[f[2]]-v[f[0]])
    for i in f:normal[i]+=q
normal/=np.linalg.norm(normal,axis=1,keepdims=True)
out=['# Same 52 vertices and 72 original triangles; UV and normals only.']
out+=['v '+' '.join(format(a,'.17g') for a in x) for x in verts]
for k in range(len(sec)):
    for j in range(13):out.append(f'vt {j/12:.17g} {k/(len(sec)-1):.17g}')
out+=['vn '+' '.join(format(a,'.17g') for a in x) for x in normal]
out.append('s 1')
out+=['f '+' '.join(f'{i+1}/{i+1}/{i+1}' for i in f) for f in faces]
(root/'hood-same-geometry.obj').write_text('\n'.join(out)+'\n')

"""Rebuild original seeded diffuse surface maps, not scanned/PBR assets."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
root=Path(__file__).resolve().parents[1]/"env"/"materials"
root.mkdir(exist_ok=True)
r=np.random.default_rng(4525);n=512
# Multi-scale low-contrast aggregate variation, instead of chunky checker blocks.
def smooth_noise(scale,sigma):
    data=np.clip(r.normal(128,sigma,(scale,scale)),0,255).astype("uint8")
    return np.asarray(Image.fromarray(data).resize((n,n),Image.Resampling.BICUBIC),dtype=float)-128
base=174+smooth_noise(11,8)+smooth_noise(61,5)+r.normal(0,3.0,(n,n))
for _ in range(700):
    x,y=r.integers(0,n,2);base[y,x]-=r.uniform(6,28)
base=np.clip(base,115,215)
concrete=np.stack([base*1.016,base,base*.986],axis=2).astype('uint8')
img=Image.fromarray(concrete);draw=ImageDraw.Draw(img,'RGBA')
for _ in range(90):
    x,y=r.integers(0,n,2);dx=int(r.integers(-13,14));dy=int(r.integers(-4,5));draw.line((x,y,x+dx,y+dy),fill=(92,87,78,int(r.integers(12,33))),width=1)
img.save(root/'concrete.png',optimize=True)
# Steel fine anisotropic original diffuse map; not a PBR roughness map.
line=r.normal(0,5,(n,1));side=r.normal(0,1.5,(1,n));metal=np.clip(192+line+side+smooth_noise(25,5)+r.normal(0,1.8,(n,n)),145,231)
steel=np.stack([metal*.975,metal,metal*1.025],axis=2).astype('uint8');img=Image.fromarray(steel);draw=ImageDraw.Draw(img,'RGBA')
for _ in range(96):
    x,y=r.integers(0,n,2);length=int(r.integers(3,20));draw.line((x,y,x+length,y),fill=(240,245,248,int(r.integers(18,56))),width=1)
img.save(root/'brushed-steel.png',optimize=True)

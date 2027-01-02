"""Rebuild original noise-based factory textures; requires pinned Pillow/numpy."""
from pathlib import Path
from PIL import Image
import numpy as np

root=Path(__file__).resolve().parents[1]/"env"/"materials"
root.mkdir(exist_ok=True)
r=np.random.default_rng(4525)
n=384
low=Image.fromarray(np.clip(r.normal(180,24,(16,16)),0,255).astype('uint8'))
low=np.asarray(low.resize((n,n),Image.Resampling.BICUBIC),dtype=float)
dust=np.clip(low + r.normal(22,10,(n,n)),105,243)
for _ in range(250):
    x,y=r.integers(0,n,2)
    dust[y,x]=r.integers(90,170)
im=np.repeat(dust.astype('uint8')[:,:,None],3,axis=2)
Image.fromarray(im).save(root/"concrete.png",optimize=True)
line=r.normal(0,8,(n,1))
side=r.normal(0,2,(1,n))
metal=np.clip(211+line+side+r.normal(0,1.9,(n,n)),160,247)
Image.fromarray(np.repeat(metal.astype('uint8')[:,:,None],3,axis=2)).save(root/"brushed-steel.png",optimize=True)

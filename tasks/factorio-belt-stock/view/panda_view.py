"""Draw the exact Panda meshes supplied with the installed PyBullet package."""
from functools import lru_cache
from pathlib import Path
import math

import numpy as np
from PIL import Image
import pybullet_data

from .geometry import DARK, Z, body_pose, rot, unit

ROOT = Path(pybullet_data.getDataPath())/"franka_panda/meshes"
MOUNT=np.array([.088,.084,.024])
LENS=np.array([.076,.073,.039])
LOOK=np.array([0.,0.,.139])


@lru_cache(maxsize=16)
def obj(name):
    """Read the OBJ triangle corners and the material palette used in the Panda URDF."""
    source=ROOT/'visual'/(name+'.obj')
    if not source.exists():
        source=ROOT/'collision'/(name+'.obj')
    points,normals,uv,indices,colors=[],[],[],[],[]
    palette={}
    materials=source.with_suffix(".mtl")
    color=(.87,.88,.89)
    if materials.exists():
        for line in materials.read_text().splitlines():
            if line.startswith("newmtl "):key=line.split()[1]
            if line.startswith("Kd "):palette[key]=[float(a) for a in line.split()[1:4]]
    for row in source.read_text().splitlines():
        if row.startswith("v "):points.append([float(t) for t in row.split()[1:4]])
        if row.startswith("vt "):uv.append([float(t) for t in row.split()[1:3]])
        if row.startswith("vn "):normals.append([float(t) for t in row.split()[1:4]])
        if row.startswith("usemtl "):color=palette.get(row.split()[1],color)
        if row.startswith("f "):
            face=[]
            for f in row.split()[1:]:
                v,t,n=(f.split("/")+["",""])[:3]
                face.append((int(v)-1,int(t or 0)-1,int(n or 0)-1))
            for j in range(2,len(face)):
                indices.extend([face[0],face[j-1],face[j]])
                colors.extend([color]*3)
    vi,ti,ni=np.array(indices).T
    xyz=np.array(points)[vi]
    if normals and ni.min()>=0:
        normal=np.array(normals)[ni]
    else:
        a,b,c=xyz.reshape(-1,3,3).transpose(1,0,2)
        normal=unit(np.cross(b-a,c-a)).repeat(3,axis=0)
    rgb=np.array(colors)
    if uv and ti.min()>=0 and (source.parent/"colors.png").exists():
        with Image.open(source.parent/"colors.png") as f:
            texture=np.asarray(f.convert("RGB"))/255.
        u,v=np.array(uv)[ti].T
        i=(np.clip(1-v,0,1)*(texture.shape[0]-1)).astype(int)
        j=(np.clip(u,0,1)*(texture.shape[1]-1)).astype(int)
        rgb=texture[i,j]
    return xyz,normal,np.clip(rgb,.12,.95)


def panda(s):
    for i,label in [*((j-1,f"link{j}") for j in range(8)), (8,"hand"),(9,"finger"),(10,"finger")]:
        xyz,normal,color=obj(label)
        s.group(i)
        if i==10:
            R=rot(Z,math.pi)
            xyz,normal=xyz@R.T,normal@R.T
        s.emit(xyz,normal,color,rough=.32,metal=.14)
    s.group(8)
    s.box(MOUNT,(.037,.032,.031),DARK,.004)
    s.pipe([(.026,.024,.023),MOUNT],.006,"6b7a83",metal=.64)
    s.cyl(LENS,.010,.010,"26373e",axis=LOOK-LENS,rough=.13)


def update(w):
    f=w.camera.scene.frame
    for i in (0,1,2,3,4,5,6,8,9,10):
        f[i]=body_pose(w.b,w.robot,i)
    for key,button in w.buttons.items():
        f[key]=body_pose(w.b,button,0)
    for name,body in w.parts.items():
        f[name]=body_pose(w.b,body)
    return f


def frame(w,view,views,width,height):
    if view=="wrist":
        m=w.camera.scene.frame[8]
        eye=m[:3,:3]@(LENS+.013*unit(LOOK-LENS))+m[:3,3]
        focus=m[:3,:3]@LOOK+m[:3,3]
        return w.camera.render(eye,focus,76,width,height,up=-m[:3,2])
    return w.camera.render(*views[view],width,height)


def keyboard(s,scene,key,word,color):
    x,y=scene[key]
    s.box((x,y,.008),(.066,.074,.016),DARK,.004)
    s.tag((x,y-.051,.001),.074,.018,word,DARK,"f8ece0")
    for side in (-1,1):
        s.fastener((x+side*.028,y+.033,.0168),.0027)
    s.group(key)
    s.box((0,0,0),(.052,.060,.018),color,.005,rough=.28)
    s.tag((0,0,.0094),.044,.015,word,color,"faf5e9")
    s.group("room")

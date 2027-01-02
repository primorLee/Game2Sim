"""Optional CAD-faithful collision decomposition of actual PAL TIAGo fingers.

Menagerie upstream converts visual STL and removes URDF collision meshes. A
single convex collision hull per nonconvex finger fills the distal jaw opening
with a fictitious tapered wall. Clip the exact original triangles into three
longitudinal slices and ask MuJoCo to hull each independently. No mesh vertex
extends outside the source CAD/its original hull. The visible original meshes,
links, inertias, joint ranges and force limits are unchanged. No new gripping
surface volume independent of the source; no attachments.
"""
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

SLICES=(('distal',-.220,-.145),('transition',-.145,-.125),('proximal',-.125,-.052))
CONTACT_GROUPS=(('tiago_left_finger','tiago_left_finger_transition'),('tiago_right_finger','tiago_right_finger_transition'))

def source_triangles(path):
    b=Path(path).read_bytes(); n=struct.unpack_from('<I',b,80)[0]
    if 84+n*50!=len(b): raise ValueError('expected exact native binary STL')
    return [tuple(struct.unpack_from('<3f',b,84+i*50+12+12*j) for j in range(3)) for i in range(n)]

def clipped(poly,z,above):
    if not poly:return []
    result=[]
    inside=lambda p:(p[2]>=z-1e-9 if above else p[2]<=z+1e-9)
    p=poly[-1]; prev=inside(p)
    for q in poly:
        curr=inside(q)
        if curr != prev:
            t=(z-p[2])/(q[2]-p[2]); v=tuple(p[k]+t*(q[k]-p[k]) for k in range(2))+(z,)
            result.append(v)
        if curr:result.append(q)
        p=q; prev=curr
    return result

def slice_vertices(triangles,z0,z1):
    # Every generated point is exactly on an original STL triangle/edge;
    # numerical rounding at 1 nm serves only XML deduplication.
    verts=set()
    for tri in triangles:
        poly=clipped(clipped(list(tri),z0,True),z1,False)
        verts.update(tuple(round(v,9) for v in p) for p in poly)
    return sorted(verts)

def decompose_native_fingers(xml):
    root=ET.fromstring(xml)
    asset=root.find('asset')
    for side in ('left','right'):
        modelmesh=asset.find(f"mesh[@name='tiago_gripper_{side}_finger_link']")
        visual=root.find(f".//geom[@name='tiago_{side}_finger']")
        if modelmesh is None or visual is None: raise ValueError('exact native TIAGo finger absent')
        body=root.find(f".//body[@name='gripper_{side}_finger_link']")
        triangles=source_triangles(modelmesh.get('file'))
        visual.set('name',f'tiago_{side}_finger_visual')
        visual.set('contype','0');visual.set('conaffinity','0')
        for seg,lo,hi in SLICES:
            verts=slice_vertices(triangles,lo,hi)
            if len(verts)<4:raise ValueError(f'insufficient source geometry vertices {seg}')
            mesh_name=f'tiago_{side}_finger_collider_{seg}'
            attrs={'name':mesh_name,'vertex':' '.join(f'{x:.9g}' for p in verts for x in p)}
            if modelmesh.get('scale'):attrs['scale']=modelmesh.get('scale')
            ET.SubElement(asset,'mesh',**attrs)
            geom_name=f'tiago_{side}_finger' if seg=='distal' else f'tiago_{side}_finger_{seg}'
            ET.SubElement(body,'geom',name=geom_name,mesh=mesh_name,type='mesh',quat=visual.get('quat','1 0 0 0'),
                          contype='1',conaffinity='1',friction='1.1 .006 .001',mass='0',group='3')
    return ET.tostring(root,encoding='unicode')

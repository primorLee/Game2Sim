"""Candidate-only original visual fidelity improvements. Not installed in frozen baseline."""
import copy,math,xml.etree.ElementTree as ET
# Neutral material approximation of real xArm's light housing and dark joint
# accents. No OEM texture/photograph or model geometry copied.
XARM_PALETTE={'link_base':(.42,.44,.46,1),'link1':(.86,.87,.86,1),'link2':(.88,.89,.88,1),
'link3':(.87,.88,.87,1),'link4':(.84,.85,.84,1),'link5':(.87,.88,.87,1),'link6':(.43,.45,.47,1)}
IIWA_PALETTE={f'lbr_iiwa_link_{i}':rgba for i,rgba in enumerate(((.28,.29,.30,1),(.84,.85,.85,1),(.84,.85,.85,1),(.91,.35,.08,1),(.84,.85,.85,1),(.84,.85,.85,1),(.91,.35,.08,1),(.48,.49,.50,1)))}
def physical_signature(root):
 return {x.get('name'):b''.join(ET.tostring(v) for v in x if v.tag in ('inertial','collision')) for x in root.findall('link')},[ET.tostring(j) for j in root.findall('joint')]
def mesh_paths(root):return [x.get('filename') for x in root.iter('mesh')]
def recolor_xarm_urdf(root):return recolor_native_visuals(root,XARM_PALETTE)
def recolor_iiwa_urdf(root):return recolor_native_visuals(root,IIWA_PALETTE)
def recolor_native_visuals(root,palette):
    """Modify only visual material assignments of native link meshes."""
    before=physical_signature(root);paths=mesh_paths(root);receipt=[]
    for link in root.findall('link'):
        name=link.get('name')
        if name not in palette:continue
        for visual in link.findall('visual'):
            mat=visual.find('material');old=mat.get('name') if mat is not None else None
            if mat is not None:visual.remove(mat)
            new=ET.SubElement(visual,'material',name='candidate-neutral-'+name)
            ET.SubElement(new,'color',rgba=' '.join(map(str,palette[name])))
            receipt.append({'native_link':name,'original_visual_material':old,'candidate_neutral_rgba':palette[name]})
    assert set(x['native_link'] for x in receipt)==set(palette)
    assert physical_signature(root)==before and mesh_paths(root)==paths
    return receipt
def bevel_box_mesh(half,bevel):
    """Original bevel visual inside conservative existing rigid collision box."""
    assert len(half)==3 and all(x>bevel>0 for x in half)
    verts=[];index={}
    for axis in range(3):
      for sign in (-1,1):
       for u in (-1,1):
        for v in (-1,1):
         other=[a for a in range(3) if a!=axis];p=[0.]*3;p[axis]=sign*half[axis];p[other[0]]=u*(half[other[0]]-bevel);p[other[1]]=v*(half[other[1]]-bevel)
         index[(axis,sign,u,v)]=len(verts);verts.append(tuple(p))
    def vertex(face,sign,sgns):
        axes=[i for i in range(3) if i!=face];return index[(face,sign,sgns[axes[0]],sgns[axes[1]])]
    faces=[]
    for axis in range(3):
      for sign in (-1,1):
       faces.append([index[(axis,sign,-1,-1)],index[(axis,sign,1,-1)],index[(axis,sign,1,1)],index[(axis,sign,-1,1)]])
    for a in range(3):
      for b in range(a+1,3):
       c=3-a-b
       for sa in (-1,1):
        for sb in (-1,1):
         ss=[0]*3;ss[a]=sa;ss[b]=sb;ss[c]=-1
         row=[vertex(a,sa,ss),vertex(b,sb,ss)]
         ss[c]=1;row.extend([vertex(b,sb,ss),vertex(a,sa,ss)]);faces.append(row)
    for sx in (-1,1):
      for sy in (-1,1):
       for sz in (-1,1):
        ss=(sx,sy,sz);faces.append([vertex(i,ss[i],ss) for i in range(3)])
    tri=[]
    def sub(a,b):return [a[i]-b[i] for i in range(3)]
    def normal(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    for face in faces:
      dot=sum(x*y for x,y in zip(normal(sub(verts[face[1]],verts[face[0]]),sub(verts[face[2]],verts[face[0]])),verts[face[0]]))
      if dot<0:face=list(reversed(face))
      for j in range(1,len(face)-1):tri.extend((face[0],face[j],face[j+1]))
    assert len(verts)==24 and len(tri)==132
    assert all(abs(p[i])<=half[i] for p in verts for i in range(3))
    return verts,tri
def candidate_player_camera():
    # Forward-oblique eye-level view to emphasize walls/ordinary utility fixtures.
    # Actual native renderer must later verify this isn't obstructed by room walls.
    return ((.88,-1.04,.69),(0,.10,.25),62,(0,0,1))

"""Translate pinned MIT MuJoCo Menagerie Kinova Gen3 arm to Bullet URDF.
Source starts from actual TidyBot Gen3 body only, retains native frames/inertia/meshes.
No physical results claimed; must validate FK parity independent of this converter.
"""
from pathlib import Path
import xml.etree.ElementTree as ET
import json,hashlib,math,copy,tempfile
import pybullet_data
src=Path(__file__).resolve().parent/'source'
def xyz(text=None):return text or '0 0 0'
def rpy(q=None):
 if not q:return '0 0 0'
 w,x,y,z=map(float,q.split());n=math.sqrt(w*w+x*x+y*y+z*z);w,x,y,z=(v/n for v in (w,x,y,z))
 rr=math.atan2(2*(w*x+y*z),1-2*(x*x+y*y));pp=math.asin(max(-1.,min(1.,2*(w*y-z*x))));yy=math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))
 return ' '.join(f'{v:.16g}' for v in (rr,pp,yy))
def build():
 assets=json.loads((src/'robot_assets.json').read_text())['files']
 for rel,sha in assets.items():
  if rel.startswith('gen3/'):assert hashlib.sha256((src/rel).read_bytes()).hexdigest()==sha
 xml=ET.parse(src/'tidybot.xml').getroot()
 mesh={q.attrib['name']:q.attrib['file'] for q in xml.findall('./asset/mesh') if q.attrib['file'].startswith('gen3/')}
 robot=ET.Element('robot',name='kinova_gen3_native_with_franka_hand')
 body=xml.find(".//body[@name='gen3/base_link']")
 parent=None
 while body is not None:
  name=body.attrib['name'].replace('/','_')
  link=ET.SubElement(robot,'link',name=name)
  i=body.find('inertial');di=list(map(float,i.attrib['diaginertia'].split()))
  inert=ET.SubElement(link,'inertial');ET.SubElement(inert,'origin',xyz=i.attrib['pos'],rpy=rpy(i.attrib.get('quat')))
  ET.SubElement(inert,'mass',value=i.attrib['mass'])
  ET.SubElement(inert,'inertia',ixx=str(di[0]),iyy=str(di[1]),izz=str(di[2]),ixy='0',ixz='0',iyz='0')
  for g in body.findall('geom'):
   klass=g.attrib.get('class','');m=g.attrib.get('mesh')
   if m not in mesh:continue
   geomtype='visual' if klass=='gen3/visual' else 'collision' if klass=='gen3/collision' else None
   assert geomtype
   gn=ET.SubElement(link,geomtype);ET.SubElement(gn,'origin',xyz=xyz(g.attrib.get('pos')),rpy=rpy(g.attrib.get('quat')))
   geom=ET.SubElement(gn,'geometry');ET.SubElement(geom,'mesh',filename=str(src/mesh[m]))
   if geomtype=='visual':
    mat=ET.SubElement(gn,'material',name='gen3_gray');ET.SubElement(mat,'color',rgba='.75294 .75294 .75294 1')
  if parent is not None:
   j=body.find('joint');joint=ET.SubElement(robot,'joint',name=j.attrib['name'],type='revolute')
   ET.SubElement(joint,'parent',link=parent);ET.SubElement(joint,'child',link=name)
   ET.SubElement(joint,'origin',xyz=body.attrib['pos'],rpy=rpy(body.attrib.get('quat')))
   # Menagerie inherited hinge local axis default z; unrestricted axes
   # receive a declared +/-2pi controller window, not claimed hard limits.
   ET.SubElement(joint,'axis',xyz=j.attrib.get('axis','0 0 1'))
   lo,hi=j.attrib.get('range',f'{-2*math.pi} {2*math.pi}').split()
   k=int(j.attrib['name'].split('_')[-1])
   ET.SubElement(joint,'limit',lower=lo,upper=hi,effort='39' if k<=4 else '9',velocity='1.2')
  parent=name
  if name=='bracelet_link':break
  body=body.find('body')
 assert parent=='bracelet_link'
 # Actual source TidyBot flange from bracelet to Robotiq base was
 # pos=0 0 -.06149039 and quat=0 -1 1 0. Preserve physical face orientation.
 # Authors attach an explicit metallic 30mm/90g compatible adapter then
 # use the existing complete Franka Hand model (not generic fingers).
 adapter=ET.fromstring('''<link name="tool_flange_adapter">
  <inertial><origin xyz="0 0 .015"/><mass value=".09"/><inertia ixx=".000023" ixy="0" ixz="0" iyy=".000023" iyz="0" izz=".000035"/></inertial>
  <visual><origin xyz="0 0 .015"/><geometry><cylinder radius=".028" length=".030"/></geometry><material name="adapter_metal"><color rgba=".56 .58 .61 1"/></material></visual>
  <collision><origin xyz="0 0 .015"/><geometry><cylinder radius=".028" length=".030"/></geometry></collision></link>''')
 robot.append(adapter)
 j=ET.SubElement(robot,'joint',name='mechanical_flange_adapter',type='fixed')
 ET.SubElement(j,'parent',link=parent);ET.SubElement(j,'child',link='tool_flange_adapter');ET.SubElement(j,'origin',xyz='0 0 -.06149039',rpy=rpy('0 -1 1 0'))
 robot.append(ET.fromstring('<joint name="mounted_franka_hand" type="fixed"><parent link="tool_flange_adapter"/><child link="panda_hand"/><origin xyz="0 0 .030"/></joint>'))
 panda=Path(pybullet_data.getDataPath())/'franka_panda/panda.urdf'
 hand=ET.parse(panda).getroot()
 for m in hand.iter('mesh'):m.set('filename',str((panda.parent/m.attrib['filename'].removeprefix('package://')).resolve()))
 for e in hand.findall('material'):robot.append(copy.deepcopy(e))
 for e in hand.findall('link'):
  if e.get('name') in ('panda_hand','panda_leftfinger','panda_rightfinger','panda_grasptarget'):robot.append(copy.deepcopy(e))
 for e in hand.findall('joint'):
  if e.get('name') in ('panda_finger_joint1','panda_finger_joint2','panda_grasptarget_hand'):robot.append(copy.deepcopy(e))
 f=tempfile.NamedTemporaryFile(prefix='factorio-kinova-gen3-',suffix='.urdf',delete=False);f.close()
 ET.indent(robot,space="  ");ET.ElementTree(robot).write(f.name,encoding='utf-8',xml_declaration=True)
 return Path(f.name)

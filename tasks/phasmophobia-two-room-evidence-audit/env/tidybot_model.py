"""Integrate actual Menagerie TidyBot MJCF with the independently created rooms."""
from pathlib import Path
from xml.etree import ElementTree as ET
from env.fetch_robot import ROOT,verify_local
from env.graphics import scene_assets
from env.scene import world

def combined(seed):
 verify_local()
 task=Path(__file__).resolve().parents[1]
 robot=ET.fromstring((task/'env/tidybot.xml').read_text())
 source=ET.fromstring(world(seed))
 # Native arm, gripper, inertia, mesh collision, constraints, and cameras are retained.
 robot.remove(robot.find('keyframe'))
 robot.find('compiler').set('meshdir','')
 for mesh in robot.find('asset').findall('mesh'):
  mesh.set('file',str((ROOT/mesh.get('file')).resolve()))
 opts=robot.findall('option')
 opts[0].set('timestep','.004')
 visual=source.find('visual')
 if visual is not None:robot.append(visual)
 aset=robot.find('asset')
 for item in source.find('asset'):aset.append(item)
 default=robot.find('default')
 for item in source.find('default'):default.insert(0,item)
 wb=robot.find('worldbody')
 for element in source.find('worldbody'):
  if element.tag=='body' and element.get('name')=='base':continue
  wb.append(element)
 # Preserve the original native solver/actuators, with finite mobile effort caps.
 for a in robot.find('actuator'):
  if a.get('name') in ('joint_x','joint_y'):
   a.set('kp','8000');a.set('kv','1200');a.set('forcerange','-700 700');a.set('forcelimited','true')
  elif a.get('name')=='joint_th':
   a.set('kp','7000');a.set('kv','600');a.set('forcerange','-170 170');a.set('forcelimited','true')
  elif a.get('name') in tuple(f'joint_{i}' for i in range(1,8)):
   # Kinova official Vision V12 URDF commanded effort limits; the source MJCF
   # 105/52 values are measured-fault thresholds, not actuator output.
   lim=39 if int(a.get('name').split('_')[-1])<=4 else 9
   a.set('forcerange',f'{-lim} {lim}');a.set('forcelimited','true')
 return ET.tostring(robot,encoding='unicode'),scene_assets()[1]

"""Load Hello Robot's published Menagerie MJCF; merge with shop scene."""
from pathlib import Path
import xml.etree.ElementTree as ET
from copy import deepcopy

ROBOT=Path(__file__).resolve().parents[1]/'downloads/stretch3'
def assemble(root):
    robot=ET.parse(ROBOT/'stretch.xml').getroot()
    for child in robot.find('asset'):
        root.find('asset').append(deepcopy(child))
    # Preserve physical joints, published collision meshes, transmissions and exclusions.
    for item in robot.find('default'):
        root.find('default').append(deepcopy(item))
    base=deepcopy(robot.find('worldbody/body'))
    base.remove(base.find('freejoint'))
    # A force-limited planar base is permitted by Game2Sim robot.md; no drivetrain claim.
    for k,(name,kind,axis,damp) in enumerate([
        ('base_x','slide','1 0 0','150'),('base_y','slide','0 1 0','150'),('base_yaw','hinge','0 0 1','6')]):
        base.insert(k,ET.Element('joint',name=name,type=kind,axis=axis,damping=damp,limited='false'))
    # Wheels remain collision shapes, but do not drive this simplified planar base.
    for node in base.iter('geom'):
        if node.get('class')=='caster' or (node.get('class')=='collision' and node.get('type')=='cylinder'):
            node.set('friction','0.04 .001 .0001'); node.set('priority','2')
        if node.get('class')=='rubber':
            # Name actual load-bearing fingertip geoms for task detector.
            pass
    for side in ('left','right'):
        body=next(n for n in base.iter('body') if n.get('name')=='rubber_tip_'+side)
        next(g for g in body.findall('geom') if g.get('class')=='rubber').set('name','finger_'+side)
    root.find('worldbody').append(base)
    for tag in ('contact','tendon','equality','sensor'):
        root.append(deepcopy(robot.find(tag)))
    actuator=root.find('actuator')
    for name,kp,kv,force in [('base_x',6000,150,58),('base_y',6000,150,58),('base_yaw',500,30,6.5)]:
        actuator.append(ET.Element('position',name=name+'_cmd',joint=name,kp=str(kp),kv=str(kv),
                                   forcelimited='true',forcerange=f'-{force} {force}'))
    # Force-limited versions of stock joint controllers; use physical telescope coupling.
    for child in robot.find('actuator'):
        if child.get('name') in ('left_wheel_vel','right_wheel_vel'):
            continue
        actuator.append(deepcopy(child))
    # Vendor guarded-motion forces are reference allowances, not servo calibration.
    settings={'lift':(2500,100,-55.8,38.1),'arm':(2000,100,-39.5,56.3),'wrist_yaw':(80,8,-4.5,4.5),
              'wrist_pitch':(80,8,-5,5),'wrist_roll':(80,8,-5,5),'gripper':(1000,20,-35,35),
              'head_pan':(25,5,-4,4),'head_tilt':(25,5,-4,4)}
    for a in actuator:
        if a.get('name') in settings:
            kp,kv,lo,hi=settings[a.get('name')]
            a.set('kp',str(kp)); a.set('kv',str(kv))
            a.set('forcerange',f'{lo} {hi}'); a.set('forcelimited','true')
    root.find('option').set('cone','elliptic')
    root.find('option').set('impratio','10')
    root.find('option').set('noslip_iterations','3')
    root.find('compiler').set('assetdir',str(ROBOT/'assets'))
    # Store custom shop texture data in MjModel VFS, not the asset dir.
    return ET.tostring(root, encoding='unicode')

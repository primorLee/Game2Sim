"""Source-faithful industrial arm + actual Franka Hand on a fixed mechanical adapter."""
from pathlib import Path
import xml.etree.ElementTree as ET
import copy,tempfile
import pybullet_data
def assembly(model):
    data=Path(pybullet_data.getDataPath())
    arm_path=data/('kuka_iiwa/model.urdf' if model=='iiwa' else 'xarm/xarm6_robot.urdf')
    panda_path=data/'franka_panda/panda.urdf'
    parse=lambda src: ET.parse(src,parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))).getroot()
    arm=parse(arm_path); hand=parse(panda_path)
    from env import visual_upgrade
    visual_upgrade.recolor_xarm_urdf(arm)
    def absolute(root,src):
        for e in root.iter('mesh'):
            s=e.attrib['filename'].removeprefix('package://')
            path=(src.parent/s).resolve()
            if not path.is_file():raise FileNotFoundError(path)
            e.set('filename',str(path))
    absolute(arm,arm_path);absolute(hand,panda_path)
    if model=='xarm6':
        from env.xarm_inertia import project_inertias
        receipts=project_inertias(arm)
        assert {v['link'] for v in receipts}=={'link2','link3'},receipts
        for tag in ('link','joint'):
            for e in arm.findall(tag):
                if e.get('name') in ('world','world_joint'):arm.remove(e)
    flange='lbr_iiwa_link_7' if model=='iiwa' else 'link6'
    # Metal flange adapter: physical thickness 30 mm, 56mm diameter,
    # 0.09 kg, attached by its own documented fixed mechanical joints.
    # Native iiwa link7 frame is behind its outward flange face 45mm.
    z=.045 if model=='iiwa' else .0
    adapter=ET.fromstring(f'''<link name="tool_flange_adapter">
      <inertial><origin xyz="0 0 .015"/><mass value=".09"/><inertia ixx=".000023" ixy="0" ixz="0" iyy=".000023" iyz="0" izz=".000035"/></inertial>
      <visual><origin xyz="0 0 .015"/><geometry><cylinder radius=".028" length=".030"/></geometry><material name="adapter_metal"><color rgba=".56 .58 .61 1"/></material></visual>
      <collision><origin xyz="0 0 .015"/><geometry><cylinder radius=".028" length=".030"/></geometry></collision></link>''')
    arm.append(adapter)
    arm.append(ET.fromstring(f'<joint name="mechanical_flange_adapter" type="fixed"><parent link="{flange}"/><child link="tool_flange_adapter"/><origin xyz="0 0 {z}"/></joint>'))
    arm.append(ET.fromstring('<joint name="mounted_franka_hand" type="fixed"><parent link="tool_flange_adapter"/><child link="panda_hand"/><origin xyz="0 0 .030"/></joint>'))
    for e in hand.findall('material'):arm.append(copy.deepcopy(e))
    for e in hand.findall('link'):
        if e.get('name') in ('panda_hand','panda_leftfinger','panda_rightfinger','panda_grasptarget'):arm.append(copy.deepcopy(e))
    for e in hand.findall('joint'):
        if e.get('name') in ('panda_finger_joint1','panda_finger_joint2','panda_grasptarget_hand'):arm.append(copy.deepcopy(e))
    arm.set('name',model+'_industrial_arm_with_franka_hand')
    f=tempfile.NamedTemporaryFile(prefix='house-'+model+'-',suffix='.urdf',delete=False);f.close()
    ET.ElementTree(arm).write(f.name,encoding='utf-8',xml_declaration=True)
    return Path(f.name)

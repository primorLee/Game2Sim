"""Replay the match with four articulated Menagerie G1s."""
from pathlib import Path
from copy import deepcopy
import xml.etree.ElementTree as ET
import math,subprocess,sys
import numpy as np
import mujoco as mj
from PIL import Image,ImageDraw,ImageFont
from .match import play

def arena():
    folder=Path(__file__).parent/'g1'
    root=ET.parse(folder/'g1.xml').getroot()
    root.find('compiler').set('meshdir',str(folder.resolve()/'assets'))
    for tag in ('actuator','sensor','keyframe'):
        root.remove(root.find(tag))
    w=root.find('worldbody')
    source=w.find('body')
    w.remove(source)
    ET.SubElement(root,'visual').append(ET.Element('global',offwidth='1280',offheight='720'))
    def box(pos,size,color):
        ET.SubElement(w,'geom',type='box',pos=' '.join(map(str,pos)),size=' '.join(map(str,size)),rgba=color+' 1',contype='0',conaffinity='0')
    white='.94 .98 .93'
    box([0,0,-.08],[12,12,.05],'.035 .095 .135')
    for j in range(12):
        box([(j-5.5)*.90,0,-.022],[.45,3.65,.022],['.065 .34 .185','.075 .39 .21'][j%2])
    def line(x,y,a,b):
        box([x,y,.002],[a,b,.002],white)
    line(0,0,.017,3)
    for side in (-1,1):
        line(0,3*side,4.5,.018)
        line(side*4.5,0,.018,3)
        line(side*3.33,0,.015,1.65)
        box([side*4.535,0,1.185],[.035,1.22,.035],white)
        for j in range(19):
            box([side*4.94,(j-9)*.13,.59],[.006,.006,.59],white)
        for j in range(10):
            box([side*4.94,0,j*.13],[.006,1.19,.006],white)
        for h in (-1,1):
            line(side*3.915,h*1.65,.585,.016)
            box([side*4.535,h*1.185,.59],[.035,.035,.59],white)
            box([side*4.74,h*1.185,1.185],[.21,.022,.022],white)
        for j in range(18):
            box([(j-8.5)*.6,side*3.68,.14],[.297,.04,.14],['.05 .15 .22','.02 .47 .48'][j%2])
    for j in range(72):
        a=j*math.pi/36
        ET.SubElement(w,'geom',type='capsule',size='.015',fromto=' '.join(str(v) for t in (a,a+math.pi/36) for v in (.86*math.cos(t),.86*math.sin(t),.004)),rgba=white+' 1')
    ET.SubElement(w,'light',pos='-2 -3 7',dir='.25 .4 -1',directional='true',diffuse='.8 .8 .8')
    ET.SubElement(w,'camera',name='main',pos='0 -7.4 9.3',xyaxes='1 0 0 0 .78 .626',fovy='40')
    ball=ET.SubElement(w,'body',name='ball',mocap='true')
    ET.SubElement(ball,'geom',type='sphere',size='.11',rgba='1 .96 .78 1')
    for axis in np.vstack([np.eye(3),-np.eye(3)]):
        ET.SubElement(ball,'geom',type='sphere',pos=' '.join(map(str,axis*.082)),size='.041',rgba='.04 .06 .1 1')
    for i in range(4):
        b=deepcopy(source)
        b.remove(b.find('freejoint'))
        b.set('mocap','true')
        for node in b.iter():
            if 'name' in node.attrib:node.set('name',str(i)+node.get('name'))
        for parent in b.iter():
            for g in list(parent.findall('geom')):
                if g.get('class')!='visual':parent.remove(g)
                elif g.get('mesh') in ('torso_link','left_shoulder_pitch_link','right_shoulder_pitch_link','pelvis','left_knee_link','right_knee_link'):
                    g.attrib.pop('material',None)
                    g.set('rgba','.025 .32 1 1' if i<2 else '1 .085 .045 1')
        w.append(b)
    return mj.MjModel.from_xml_string(ET.tostring(root,encoding='unicode'))

def render(path,seed=3):
    score,events,frames=play(('combine','combine'),seed,record=True)
    m=arena()
    d=mj.MjData(m)
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf' if sys.platform=='darwin' else 'DejaVuSans-Bold.ttf',23)
    proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','25','-i','-','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',path],stdin=subprocess.PIPE)
    with mj.Renderer(m,720,1280) as r:
        for k,(t,p,yaw,phase,swing,q,goals) in enumerate(frames):
            d.mocap_pos[0]=q[:3]
            d.mocap_quat[0]=q[3:]
            for i,a in enumerate(yaw):
                d.mocap_pos[i+1]=[*p[i],.79]
                d.mocap_quat[i+1]=[math.cos(a/2),0,0,math.sin(a/2)]
                joints=d.qpos[i*29:(i+1)*29]
                speed=min(1,abs(phase[i]-frames[max(k-1,0)][3][i])*2.5)
                for j in range(2):
                    step=math.sin(phase[i]+j*math.pi)*speed
                    kick=math.sin(math.pi*swing[i]/.32) if j==1 else 0
                    bend=.18+.43*max(step,0)
                    joints[j*6:j*6+6]=[-bend/2-.30*step-.69*kick,0,0,bend,-bend/2+.30*step,0]
                    joints[15+j*7:22+j*7]=[.2+.32*step,.22*(1-2*j),0,1.1,0,0,0]
            mj.mj_forward(m,d)
            r.update_scene(d,camera='main')
            im=Image.fromarray(r.render())
            draw=ImageDraw.Draw(im)
            draw.rounded_rectangle((356,12,924,60),12,fill='#0c1c30')
            for x,label,c in [(441,'BLUE','#69baff'),(572,str(goals[0]),'white'),(640,f'{60-int(t):02d}s','#ffda65'),(708,str(goals[1]),'white'),(839,'RED','#ff7864')]:
                draw.text((x,36),label,font=font,fill=c,anchor='mm')
            draw.text((28,688),'G1   /   2 v 2      •      PLAY FOOTBALL',font=font,fill='white',anchor='lm')
            recent=next((e for e in reversed(events) if e['t']<=t),None)
            if recent and t-recent['t']<.65:
                draw.text((1240,688),('BLUE' if recent['team']==0 else 'RED')+'   '+recent['event'].upper(),font=font,fill='#ffdf80',anchor='rm')
            proc.stdin.write(im.tobytes())
        draw.rectangle((355,12,925,60),fill='#0c1c30')
        draw.text((640,36),f'FULL TIME     BLUE  {score[0]}  -  {score[1]}  RED',font=font,fill='white',anchor='mm')
        for _ in range(50):proc.stdin.write(im.tobytes())
    proc.stdin.close()
    assert proc.wait()==0
if __name__=='__main__':render(sys.argv[1])

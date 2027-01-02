"""Render recorded poses through MuJoCo. Pillow draws telemetry, never the world."""
from pathlib import Path
import json,os,sys
from functools import lru_cache
import numpy as np
import mujoco as mj
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg as ff
from env.scene import model
from env.light import lights
meta=json.loads(Path("task.json").read_text(encoding="utf8"))
out=Path('../../media')/meta['id']
out.mkdir(exist_ok=True,parents=True)
W,H=1440,810
FPS=20

@lru_cache(None)
def font(n):
    for p in ('segoeuib.ttf','DejaVuSans-Bold.ttf','Arial.ttf'):
        try:return ImageFont.truetype(p,n)
        except OSError:pass
    return ImageFont.load_default(n)

def meter(events):
    done=set()
    wood=57
    spark=False
    cmd={}
    for e in events:
        n=e['event']
        if n=='command':cmd=e
        if n=='install':done.add(e['item'])
        if n=='remove':done.discard(e['item'])
        if n=='ignite':spark=True
        if 'wood' in e:wood=e['wood']
    k=cmd.get('item') or ''
    tool=cmd.get('tool','transfer')
    stage={'push':'Sliding the workbench','ignite':'Pressing the igniter','check':'Checking the structure'}.get(tool)
    if not stage:
        phase=k.rstrip('01234')
        names=dict(base='Laying the floor',rear='Lining the back wall',left='Stacking the left wall',right='Stacking the right wall',roof='Setting the roof',door='Fitting the door',torch='Placing the torch',bench='Carrying the workbench',chair='Furnishing the room',table='Building a spare table')
        stage=names.get(phase,phase)
        if k[-1:].isdigit():stage+='   /   '+str(int(k[-1])+1)
    end=events[-1]['event'] if events else ''
    if end=='drive':
        stage=('Hauling timber to site' if events[-1]['loaded'] else 'Driving to the depot')
    if end=='built':stage='Cabin complete'
    if end=='out_of_wood':stage='Not enough wood for the roof'
    return done,wood,spark and 'torch' in done,tool,k,stage,end

def label(im,x,y,text,n,fg='#f8f6e8',anchor='lm'):
    ImageDraw.Draw(im).text((x,y),text,fill=fg,font=font(n),anchor=anchor)
def plate(im,box,opacity=220):
    x,y,w,h=box
    patch=Image.new('RGBA',(w,h),(16,26,27,opacity))
    im.paste(patch,(x,y),patch)

def overlay(im,wrist,state,tag,t,rate,inside=False):
    done,wood,lit,tool,k,stage,end=state
    gold='#ffd48b'
    mint='#9fe7c0'
    structure=sum(a.startswith(('base','rear','left','right','roof')) for a in done)
    total=len(done-{'table'})
    plate(im,(24,22,450,76))
    label(im,43,45,'HUSKY   /   PINE HOMESTEAD   /   '+('REUSE' if tag=='win' else 'EXTRA TABLE'),16,gold)
    label(im,43,74,stage,23)
    if not inside:
        plate(im,(W-293,22,269,184))
        im.paste(wrist,(W-287,28))
        label(im,W-282,188,'WRIST     /     '+meta['robot']['model'].split(' + ')[-1],14)
    plate(im,(24,H-76,W-48,54))
    for x,text,c in [(43,f'WOOD   {wood}',gold),(202,f'FRAME   {structure} / 20',mint),(414,f'BUILT   {total} / 24',mint),(604,'FIRE   '+('ON' if lit else 'OFF'),gold),(756,'SCORE   '+str(int(end=='built'))+' / 1',mint),(940,'SEED   00','#c6d6d0'),(1085,f'{t:06.2f} s','#e6e7dc'),(1250,'1x  REAL TIME' if rate==1 else f'{rate}x  SPEED',gold)]:
        label(im,x,H-50,text,17,c)
    return im
def smooth(f):
    f=max(0,min(1,f))
    return f*f*(3-2*f)
def set_camera(m,name,eye,look,fov):
    n=np.subtract(eye,look)
    n=n/np.linalg.norm(n)
    x=np.cross([0,0,1],n); x=x/np.linalg.norm(x)
    m.cam(name).pos[:]=eye
    mj.mju_mat2Quat(m.cam(name).quat,np.stack((x,np.cross(n,x),n),axis=1).ravel())
    m.cam(name).fovy[0]=fov

def framing(m,t,duration,cmd,k,phase,end,walk=0,y=0):
    eye,focus,angle=(1.17,-.25,.55),(.423,0,.109),40
    if cmd=='check':
        a=smooth((phase+walk)/4.8)
        eye=(1.06,-.303+.41*a,.39-.166*a)
        focus=(.41,0,.111)
        angle=36-5*a
    elif cmd=='push' or cmd=='ignite':return 'assembly' if cmd=='push' else 'detail'
    elif cmd=='transfer' and k.startswith(('base','left','right','rear','roof')):
        if phase<4.9 or 7.35<=phase<11.28 or (phase<11.28 and k!='base0'):
            eye=(-1.58,y-1.03,.83)
            focus=(.017,y,.076)
            angle=43
            if phase>=7.35 and k=='base0':
                eye=(.96,y-1.7,.84)
                focus=(.057,y,.13)
                angle=44
        elif phase<7.35:
            eye=(1.43,y-.484,.627)
            focus=(.479,y+.11,.11)
            angle=51
        elif k.startswith('roof'):
            eye=(1.174,-.193,.526)
            focus=(.408,0,.134)
            angle=37
        elif k.startswith('base'):
            eye=(1.04,-.303,.577)
            focus=(.412,0,.076)
            angle=42
    elif phase<4.85:return 'player'
    else:return 'assembly'
    set_camera(m,'player',eye,focus,angle)
    return 'player'

def make(tag,preview=False,source=None):
    z=np.load(source or f'recordings/{tag}-0.npz')
    t,q,counts=z['time'],z['qpos'],z['event_count']
    ev=json.loads(str(z['events']))
    m=model(True)
    d=mj.MjData(m)
    assert q.shape[1]==len(d.qpos)
    default=(m.cam('player').pos.copy(),m.cam('player').quat.copy(),m.cam('player').fovy.copy())
    def snap(tm,rate,walk=0,cam=None,clean=False):
        i=min(len(t)-1,max(0,np.searchsorted(t,tm,side='right')-1))
        entries=ev[:max(1,counts[i])]
        cmd=next(e for e in reversed(entries) if e['event']=='command')
        state=meter(entries)
        d.time=t[i]+walk
        d.qpos[:]=q[i]
        lights(m,d,state[2])
        m.cam('player').pos[:],m.cam('player').quat[:],m.cam('player').fovy[:]=default
        v=cam or framing(m,tm,t[-1],state[3],state[4],tm-cmd['t'],state[-1],walk,q[i,1])
        mj.mj_forward(m,d)
        a.update_scene(d,camera=v)
        im=Image.fromarray(a.render())
        if clean:return im
        b.update_scene(d,camera='wrist')
        return overlay(im,Image.fromarray(b.render()),state,tag,tm,rate,False)
    with mj.Renderer(m,H,W,max_geom=4200) as a,mj.Renderer(m,144,256,max_geom=4200) as b:
        if tag=='win':
            for name,tm,cam,tail in [('wide',1.6,None,0),('load',6.38,None,0),('drive',9.17,None,0),('floor',78.33,None,0),('back',154.32,None,0),('room',183.1,'assembly',0),('wall',309.1,'assembly',0),('roof',354.9,'detail',0),('detail',t[-1],'detail',0),('finish',t[-1],None,2.5),('wrist',6.19,'wrist',0)]:
                snap(tm,1,tail,cam,True).save(out/(name+'.jpg'),quality=94)
        if preview:return
        gen=ff.write_frames(str(out/(tag+'.mp4')),(W,H),fps=FPS,codec='libx264',quality=None,macro_block_size=1,output_params=['-threads','3','-vf','scale=1280:720','-crf','24','-preset','veryfast','-movflags','+faststart'])
        gen.send(None)
        steps=[e['t'] for e in ev if e['event'] in ('push','ignite','denied','built') or e['event']=='install' and e['item'] in ('base0','rear0','roof2')]
        frames=[]
        at=0
        try:
            while at<t[-1]:
                rate=1 if at<12.8 or any(-.32<=v-at<=2.05 for v in steps) else 8
                gen.send(snap(at,rate).tobytes())
                frames.append([round(at,4),rate])
                at+=rate/FPS
            for j in range(72):
                end=snap(t[-1],1,j/FPS)
                gen.send(end.tobytes())
                frames.append([round(t[-1],4),1])
            end.save(out/(tag+'-end.jpg'),quality=94)
        finally:gen.close()
        (out/(tag+'-clock.json')).write_text(json.dumps(frames))
        print(meta['id'],tag,len(frames),flush=True)
if __name__=='__main__':
    make(sys.argv[1] if len(sys.argv)>1 else 'win','--preview' in sys.argv,sys.argv[-1] if '--source' in sys.argv else None)

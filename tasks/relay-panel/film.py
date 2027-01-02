"""Render the recorded MuJoCo state directly, then draw a telemetry overlay."""
import os,sys,json
from pathlib import Path
from functools import lru_cache
import numpy as np,mujoco as mj,imageio_ffmpeg as ff
from PIL import Image,ImageDraw,ImageFont
from env import scene,controls
from env.rules import Game, N
from policies.plans import consistent, opening

task=json.loads(Path('task.json').read_text())
robot=task['robot']['model']
out=Path('../../media')/task['id']
out.mkdir(exist_ok=True,parents=True)
ink='#0e171d'
bg='#17252d'
muted='#a6bac3'
white='#f1f2e8'
gold='#ffca72'
mint='#76e7bb'
bad='#ff917a'
accent=gold
@lru_cache(None)
def font(size,bold=True,mono=False):
    names=['consolab.ttf' if mono else 'segoeuib.ttf' if bold else 'segoeui.ttf','DejaVuSansMono.ttf' if mono else 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf','Arial.ttf']
    for n in names:
        try:return ImageFont.truetype(n,size)
        except OSError: pass
    return ImageFont.load_default(size)

def cell(i):return 'ABCD'[i%4]+str(i//4+1)
def draw(im,events,t,rate,plan,q,clues):
    dr=ImageDraw.Draw(im)
    def txt(x,y,s,size=21,color=white,bold=True,mono=False):
        dr.text((x,y),str(s),font=font(size,bold,mono),fill=color,anchor='lm')
    def rect(x,y,w,h,c):
        dr.rectangle((x,y,x+w-1,y+h-1),fill=c)
    def tag(x,y,label):
        rect(x,y,16+len(label)*10,28,ink)
        txt(x+8,y+14,label,16,white,True,True)
    rect(0,0,1600,70,bg)
    rect(0,0,7,70,accent)
    txt(25,33,'RELAY  /  PANEL',28,accent)
    txt(354,34,robot,24)
    txt(759,35,'PLAN   '+plan.upper().replace('_',' '),18,white,True,True)
    txt(1070,35,'SEED  00',18,muted,True,True)
    txt(1224,35,'MuJoCo   3.3.7',19,muted)
    txt(1455,34,'REAL TIME' if rate==1 else '      '+str(rate)+'x',20,gold,True,True)
    tag(29,95,'PLAYER')
    tag(1197,95,'OUTSIDE')
    tag(1197,334,'WRIST')
    cmd=next((e for e in reversed(events) if e['event']=='command'),{})
    kind=cmd.get('tool','')
    end=events[-1]['event'] if events else ''
    success=end=='clear'
    fail=end in ('trip','budget','timeout')
    clear=int(success)
    turned=any(e['event']=='turn' for e in events)
    pushed=any(e['event']=='push' for e in events)
    score=0
    rect(1184,562,400,170,bg)
    rect(16,748,1568,136,bg)
    presses=sum(e['event']=='press' for e in events)
    score=len(clues)-7
    flag=None
    for e in events:
        if e['event']=='place':flag=e['cell']
        if e['event']=='unmark':flag=None
    pos=cmd.get('cell',0)
    action={'push':'Advance the flag tray','turn':'Swing the gate clear of the flag','mark':'Mark '+cell(pos),'press':'Press '+cell(pos)}.get(kind,'Read the board')
    if end=='clear': action='All safe cells revealed'
    if end=='budget':action='No presses left  /  one safe cell hidden'
    if end=='trip': action='Mine triggered'
    if end=='reveal' and any(e['event']=='chord' and abs(e['t']-events[-1]['t'])<.001 for e in events):action='Chord  /  two cells revealed'
    hit=events[-1] if end=='trip' else {}
    colors=['#d0dbde','#67c4ff','#63de92','#fc947e','#c99fff']
    for i in range(16):
        x=1202+i%4*37;y=577+i//4*36
        mine=i in hit.get('mines',())
        rect(x,y,33,32,'#a83b2f' if i==hit.get('cell') else '#663432' if mine else '#213f43' if i in clues else '#4e6067')
        txt(x+10,y+16,'F' if flag==i else 'X' if mine else clues.get(i,''),19,gold if flag==i else white if mine else colors[clues.get(i,0)],True,True)
        if kind in ('press','mark') and i==pos:
            dr.rectangle((x,y,x+32,y+31),outline=bad if fail else gold,width=2)
    # Display the inference that can be made from visible numbers alone.
    possible = consistent(clues)
    if len(possible)==2:
        common,number,_=opening(Game(0).clues)
        reason=f'Both layouts put a mine on {cell(common)}'
        if flag==common and plan!='singles':
            reason=f'{cell(number)} touches 1 flag. Open both other neighbors'
    else:
        reason='One layout fits the visible numbers'
        if kind=='press' and pos not in clues:
            reason=cell(pos)+(' is a mine in the only possible layout' if pos in possible[0] else ' is safe in the only possible layout')
    if end=='budget':reason='Single presses need five moves'
    if end=='trip':reason='The second press hit '+cell(hit['cell'])
    if end=='clear':reason='Four presses revealed five safe cells'
    rect(34,682,15+len(reason)*11,35,ink)
    txt(42,699,reason,18,white,True,True)
    txt(1380,600,'GATE OPEN' if turned else 'GATE CLOSED',21,accent)
    txt(1380,647,'FLAG    '+(cell(flag) if flag is not None else '--'),18,white,True,True)
    txt(1380,695,'MINES LEFT   '+str(4-int(flag is not None)),18,muted,True,True)
    stats=[('PRESSES LEFT',str(4-presses)+' / 4'),('SAFE CELLS',str(score)+' / 5'),('TRAY','OUT' if pushed else 'IN')]
    limit=45
    txt(37,778,'PASS' if success else 'FAIL' if fail else 'CURRENT ACTION',17,mint if success else bad if fail else muted)
    txt(37,823,action,27,bad if fail else white)
    for x,(k,v) in zip([545,712,878,1046,1230,1428],[('TIME LEFT',f'{max(0,limit-t):05.2f}s'),('GAME SCORE',str(clear)+' / 1'),('PROGRESS',score),*stats]):
        txt(x,778,k,16,muted)
        txt(x,822,v,29,accent if k in ('GAME SCORE','PROGRESS') else white,True,True)
    rect(37,864,1525,4,'#31414b')
    rect(37,864,max(1,int(1525*t/limit)),4,bad if fail else accent)

def movie(tag,m,d,main,side,preview):
    z=np.load('recordings/'+tag+'-0.npz')
    times,q,count=z['time'],z['qpos'],z['event_count']
    ev=json.loads(str(z['events']))
    plan='invert' if tag=='trip' else task['plans']['win' if tag=='win' else 'lose']
    steps=[e['t'] for e in ev if e['event'] in ('push','turn','press','grasp','chord','place')]
    def render(at,rate):
        i=min(len(times)-1,int(np.searchsorted(times,at)))
        events=ev[:max(1,count[i])]
        d.qpos[:]=q[i]
        d.time=times[i]
        mj.mj_forward(m,d)
        controls.indicators(m,d)
        clues={}
        clues=Game(0).clues
        for e in events:
            if e['event']=='reveal':clues[e['cell']]=e['digit']
        hit=events[-1] if events and events[-1]['event']=='trip' else {}
        scene.paint(m,clues,hit.get('cell'),hit.get('mines',()))
        def snap(v,name):
            v.update_scene(d,camera=name)
            return Image.fromarray(v.render())
        im=Image.new('RGB',(1600,900),ink)
        im.paste(snap(main,'panel'),(16,84))
        im.paste(snap(side,'wide'),(1184,84))
        im.paste(snap(side,'wrist'),(1184,323))
        draw(im,events,d.time,rate,plan,q[i],clues)
        return im
    if tag=='win':
        for k,t in [('push',2.89),('turn',7.1),('finish',times[-1])]:
            render(t,1).save(out/(k+'.jpg'),quality=95)
        for k,t in [('wide',12.6),('detail',14.5),('wrist',11),('panel',18.5)]:
            render(t,1)
            main.update_scene(d,camera=k)
            Image.fromarray(main.render()).save(out/(k+'.jpg'),quality=95)
    if preview:
        render(times[-1],1).save(out/(tag+'-end.jpg'),quality=94)
        return
    gen=ff.write_frames(str(out/(tag+'.mp4')),(1600,900),fps=24,codec='libx264',quality=None,macro_block_size=1,
        output_params=['-threads','1','-preset','veryfast','-crf','19','-movflags','+faststart'])
    gen.send(None)
    at=0.
    frames=[]
    try:
        while at<times[-1]:
            rate=1 if any(-.22<=t-at<=2 for t in steps) else (3)
            gen.send(render(at,rate).tobytes())
            frames.append([round(at,5),rate])
            at+=rate/24
        end=render(times[-1],1)
        end.save(out/(tag+'-end.jpg'),quality=94)
        for _ in range(36):gen.send(end.tobytes())
    finally:gen.close()
    (out/(tag+'-clock.json')).write_text(json.dumps(frames))
    print(task['id'],tag,len(frames)+36,flush=True)

if __name__=='__main__':
    m=scene.model()
    d=mj.MjData(m)
    with mj.Renderer(m,648,1152,max_geom=3500) as a,mj.Renderer(m,225,400,max_geom=3500) as b:
        for tag in (['win','loss','trip'] if 'panda' in robot.lower() else ['win']):
            movie(tag,m,d,a,b,'--preview' in sys.argv)

"""Native review video and title-free camera evidence from actual recordings."""
import argparse,bisect,gzip,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.physics import FieldRobot
from PIL import Image,ImageDraw,ImageFont
import numpy as np
TICK=.004
def load_light(record):
 with gzip.open(record,'rt') as f:
  return [dict(t=r['t'],act=r['act'],events=r['events']) for l in f for r in [json.loads(l)]]
def timeline(rows):
 ticks=[round(r['t']/TICK) for r in rows];spans=[];required={0,len(rows)-1}
 kinds={'grip_contact','instrument_deployed','survey_sample','evidence_observed','journal_selected','identified','unsolved'}
 matacts={'grasp','release','place','scan','press'}
 for i,r in enumerate(rows):
  if r['act'] in matacts or any(e['event'] in kinds for e in r['events']):
   lo=max(0,bisect.bisect_left(ticks,ticks[i]-180));hi=min(len(rows)-1,bisect.bisect_left(ticks,ticks[i]+100))
   spans.append((lo,hi));required.update((lo,hi))
   if any(e['event'] in kinds for e in r['events']):required.update((i,max(0,i-1)))
 merged=[]
 for a,b in spans:
  if merged and a<=merged[-1][1]:merged[-1][1]=max(merged[-1][1],b)
  else:merged.append([a,b])
 boundaries=sorted(required)
 schedule=[];j=0;pts=0
 while j<len(rows)-1:
  normal=any(a<=j<b for a,b in merged)
  n=min(len(rows)-1,j+(3 if normal else 24));k=bisect.bisect_right(boundaries,j)
  if k<len(boundaries):n=min(n,boundaries[k])
  if ticks[n]==ticks[j]:j=n;continue # repeated exact terminal state, no invented duration
  delta=ticks[n]-ticks[j];dur=delta if normal else max(1,round(delta/8))
  schedule.append((j,pts,dur,delta/dur));pts+=dur;j=n
 schedule.append((len(rows)-1,pts,500,0.))
 return schedule
def sha(a):return hashlib.sha256(a.tobytes()).hexdigest()
def place(canvas,a,rect):
 x,y,w,h=rect;im=Image.fromarray(a);k=min(w/im.width,h/im.height);size=(round(im.width*k),round(im.height*k));ox=x+(w-size[0])//2;oy=y+(h-size[1])//2
 im=im.resize(size,Image.Resampling.LANCZOS);canvas.paste(im,(ox,oy));return (ox,oy,*size)
def compose(head,external,wrist,row,plan,seed,speed):
 canvas=Image.new("RGB",(1280,720),(16,22,23));draw=ImageDraw.Draw(canvas)
 def txt(x,y,v,z=15,col=(235,240,232)):draw.text((x,y),str(v),font=ImageFont.load_default(size=z),fill=col)
 main_name=row['camera'];other_name='wrist' if main_name=='head' else 'head'
 main_rgb=head if main_name=='head' else wrist
 other_rgb=wrist if other_name=='wrist' else head
 portrait=main_rgb.shape[0]>main_rgb.shape[1]
 if portrait:
  main=place(canvas,main_rgb,(12,24,522,684))
  ext=place(canvas,external,(550,42,402,300));other=place(canvas,other_rgb,(550,386,402,300))
  txt(550,22,'EXTERNAL · SAME NATIVE SIM',14);txt(550,366,'NATIVE '+other_name.upper()+' CAMERA',14)
  hud=(968,12,1268,690);hx=978
 else:
  main=place(canvas,main_rgb,(16,28,928,680))
  ext=place(canvas,external,(968,250,288,216));other=place(canvas,other_rgb,(968,481,288,216))
  txt(968,228,'EXTERNAL · SAME NATIVE SIM',12);txt(968,466,'NATIVE '+other_name.upper()+' CAMERA',13)
  hud=(952,12,1268,219);hx=968
 txt(16,4,'ACTIVE NATIVE '+main_name.upper()+' VIEW',14,(161,224,197))
 # The main view is an actual native agent-visible camera, retaining every
 # pixel ray and aspect ratio. Labels and score are postprocessed outside it.
 draw.rounded_rectangle(hud,radius=8,fill=(27,36,39))
 txt(hx,21,'EVIDENCE INVESTIGATION',17)
 outcome=next((e["event"] for e in row["events"] if e["event"] in ("identified","unsolved","investigation_timeout","stopped")),None)
 score=int(row["score"]);col=(166,234,185) if score==100 else (235,240,232)
 txt(hx,45,f'SCORE {score} / 100',27,col)
 if score==100:txt(hx,77,'CORROBORATED IDENTITY',13,(161,224,197))
 elif outcome in ("unsolved","investigation_timeout","stopped"):txt(hx,77,'NOT SOLVED',15,(244,168,126))
 else:txt(hx,77,'LIVE BENCHMARK SCORE',13,(170,189,190))
 txt(hx,97,f'{plan} / seed {seed:02} / {speed:.2f}x',14)
 txt(hx,115,f'Sim {row["t"]:.2f}s | {row["act"]}',14)
 sv=row["survey"];ev=row["evidence"];j=row.get("journal_selection",{}).get("selected","")
 txt(hx,135,'Survey: '+', '.join(f'{a}: {v}C' for a,v in sv.items()),13)
 txt(hx,153,'T: '+str(ev.get("thermometer","-"))+' C / EMF: '+str(ev.get("emf","-")),14)
 txt(hx,171,'Writing: '+str(ev.get("book","-"))+' / tools: '+str(len(row["deployed"]))+'/3',14)
 txt(hx,190,'Journal: '+(j or '-'),14)
 if portrait:
  txt(hx,226,'ACTIVE NATIVE '+main_name.upper()+' VIEW (LEFT)',13,(161,224,197))
  txt(hx,248,'Agent camera: '+row["camera"],13)
  txt(hx,291,'CURRENT OBJECTIVES',14)
  for k,(label,done) in enumerate((("Both room samples",len(sv)==2),("Three physical tools",len(row["deployed"])==3),("Three observed clues",len(ev)==3),("Physical journal choice",bool(j)),("Correct identity",score==100))):
   txt(hx,321+32*k,("[x] " if done else "[ ] ")+label,14,(166,234,185) if done else (170,189,190))
 return canvas,{main_name:main,'external':ext,other_name:other}

def intro_frame(picture):
 # The same exact initial native state under an explicitly editorial title
 # overlay, not synthetic gameplay footage or fabricated elapsed sim time.
 im=Image.blend(picture,Image.new("RGB",picture.size,(10,16,19)),.78)
 draw=ImageDraw.Draw(im)
 lines=[("Two-room evidence investigation",39,(242,208,115)),
        ("Carry the real thermometer and survey both rooms.",21,(232,239,236)),
        ("Physically deploy all three evidence instruments in one room.",21,(232,239,236)),
        ("Retreat, read actual emitted clues, then press the physical journal choice.",21,(232,239,236)),
        ("Reference solver; every executed action uses native robot dynamics.",18,(181,214,213))]
 y=215
 for txt,z,col in lines:
  font=ImageFont.load_default(size=z);w=draw.textlength(txt,font=font)
  draw.text(((1280-w)/2,y),txt,font=font,fill=col);y+=z+18
 return im

def terminal_frame(picture,row):
 """Editorial terminal card derived exclusively from final actual raw state."""
 im=Image.blend(picture,Image.new("RGB",picture.size,(10,16,19)),.78)
 draw=ImageDraw.Draw(im);won=int(row["score"])==100
 choice=row.get("journal_selection",{}).get("selected","") or "none"
 clues=row["evidence"];sv=row["survey"]
 lines=[("Identity confirmed" if won else "Investigation unresolved",39,(166,234,185) if won else (242,177,115)),
        (f'Actual benchmark score {row["score"]} of 100',23,(232,239,236)),
        (f'{len(sv)} room samples; {len(row["deployed"])} physical tools; {len(clues)} observed evidence readings',19,(232,239,236)),
        (f'Physical journal selection: {choice}',22,(232,239,236)),
        (f'Simulated time {row["t"]:.2f} s. Native recorded terminal state.',18,(181,214,213))]
 y=225
 for txt,z,col in lines:
  font=ImageFont.load_default(size=z);w=draw.textlength(txt,font=font)
  draw.text(((1280-w)/2,y),txt,font=font,fill=col);y+=z+16
 return im
def restore(robot,row):
 robot.data.qpos[:]=row['qpos'];robot.data.qvel[:]=row['qvel'];robot.data.ctrl[:]=row['ctrl'];robot.update_displays(row['evidence']);robot.mj.mj_forward(robot.model,robot.data)
def raw_record(record,indices):
 with gzip.open(record,'rt') as f:
  for i,l in enumerate(f):
   if i in indices:yield i,json.loads(l)
def stills(record,seed,out):
 rows=load_light(record);events=[]
 for i,r in enumerate(rows):
  for e in r['events']:
   if e['event']=='action' and e.get('action')=='grasp':events.append((i,e['t']))
 known={};ts=[r['t'] for r in rows]
 for k,(_,t) in enumerate(events):
  for delta in (.35,.7,1.1,1.5,2.0):
   j=max(0,bisect.bisect_right(ts,t-delta)-1);known.setdefault(j,[]).append((k,t,delta))
 robot=FieldRobot(seed);out.mkdir(parents=True,exist_ok=True);manifest=[]
 try:
  for i,row in raw_record(record,set(known)):
   restore(robot,row)
   for k,t,delta in known[i]:
    arr=robot.camera_rgb('wrist');name=f'pregrasp-{k+1}-{delta:.2f}s-wrist.png';Image.fromarray(arr).save(out/name)
    manifest.append(dict(file=name,source_index=i,t=row['t'],grasp_command_t=t,camera='wrist',sha256=hashlib.sha256((out/name).read_bytes()).hexdigest()))
 finally:robot.close()
 (out/'pregrasp.json').write_text(json.dumps(manifest,indent=2)+'\n')
def evidence_stills(record,seed,out):
 """Native actual evidence displays and selector at recorded event states."""
 rows=load_light(record);idx={}
 emitted=set()
 for i,r in enumerate(rows):
  for e in r['events']:
   if e['event']=='evidence_observed':
    emitted.add(e['instrument'])
    if len(emitted)==3 and 'evidence' not in idx:idx['evidence']=i
   elif e['event']=='journal_selected':idx['selection']=i
 robot=FieldRobot(seed);out.mkdir(parents=True,exist_ok=True);manifest=[]
 def save(arr,name,j,row,camera,kind):
  path=out/name;Image.fromarray(arr).save(path)
  manifest.append(dict(file=name,raw_index=j,t=row['t'],camera=camera,kind=kind,rgb_sha256=sha(arr),png_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
 def ext(point,dist,az,el=-30):
  c=robot.mj.MjvCamera();robot.mj.mjv_defaultCamera(c);c.lookat[:]=point;c.distance=dist;c.azimuth=az;c.elevation=el
  robot.renderer.update_scene(robot.data,camera=c,scene_option=robot.visual_option);return robot.renderer.render().copy()
 try:
  for j,row in raw_record(record,set(idx.values())):
   restore(robot,row)
   kind=next(k for k,i in idx.items() if i==j)
   for camera in ('head','wrist'):
    save(robot.camera_rgb(camera),f'{kind}-{camera}.png',j,row,camera,'native-agent')
   if kind=='evidence':
    for k,name in enumerate(('thermometer','emf','book')):
     point=robot.xyz(k);az=30 if point[0]<0 else 150
     save(ext(point,.36,az),f'evidence-{name}-external.png',j,row,'reviewer free camera','same-native-physics-renderer')
   else:
    from env.scene import JOURNAL_X,JOURNAL_Y,JOURNAL_Z
    from env.rules import KINDS
    choice=row['journal_selection']['selected'];point=(JOURNAL_X,JOURNAL_Y[KINDS.index(choice)],JOURNAL_Z)
    save(ext(point,.65,150),f'selection-physical-button-external.png',j,row,'reviewer free camera','same-native-physics-renderer')
 finally:robot.close()
 (out/'evidence-stills.json').write_text(json.dumps({'record_sha256':hashlib.sha256(record.read_bytes()).hexdigest(),'frames':manifest},indent=2)+'\n')
def render(record,seed,plan,out):
 rows=load_light(record);sched=timeline(rows);by={j:(pts,duration,speed) for j,pts,duration,speed in sched}
 robot=FieldRobot(seed);cam=robot.mj.MjvCamera();robot.mj.mjv_defaultCamera(cam);cam.distance=2.3;cam.elevation=-26
 manifest=[]
 try:
  with tempfile.TemporaryDirectory(prefix='native-review-frames-',dir=out.parent) as dd:
   tmp=Path(dd);concat=[];lastpath=None
   for frame,(i,row) in enumerate(raw_record(record,set(by))):
    pts,duration,speed=by[i];restore(robot,row)
    head=robot.camera_rgb('head');wrist=robot.camera_rgb('wrist')
    cam.lookat[:]=(*robot.base,.90);cam.azimuth=30 if robot.base[0]<=0 else 150
    robot.renderer.update_scene(robot.data,camera=cam,scene_option=robot.visual_option)
    external=robot.renderer.render().copy();picture,viewports=compose(head,external,wrist,row,plan,seed,speed)
    if frame==0:
     intro=tmp/'intro.jpg';intro_frame(picture).save(intro,quality=93,subsampling=0)
     concat.extend([f"file '{intro.name}'","option framerate 250","duration 3.000"])
    path=tmp/f'{frame:05}.jpg';picture.save(path,quality=93,subsampling=0)
    concat.extend([f"file '{path.name}'","option framerate 250",f"duration {duration*TICK:.3f}"])
    lastpath=path
    manifest.append(dict(frame=frame,raw_index=i,sim_t=row['t'],pts_tick=pts+750,duration_ticks=duration,speed=speed,model_camera=row['camera'],source_rgb_sha256={'head':sha(head),'external':sha(external),'wrist':sha(wrist)},viewports=viewports))
    if frame%50==0:print(f'{out.name}: {frame}/{len(sched)}',flush=True)
   terminal=tmp/'terminal.jpg';terminal_frame(picture,row).save(terminal,quality=93,subsampling=0)
   concat.extend([f"file '{terminal.name}'","option framerate 250","duration 3.000",f"file '{terminal.name}'","option framerate 250"])
   (tmp/'timeline.ffconcat').write_text('ffconcat version 1.0\n'+'\n'.join(concat)+'\n')
   subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(tmp/'timeline.ffconcat'),'-an','-c:v','libx264','-crf','23','-preset','ultrafast','-threads','2','-pix_fmt','yuv420p','-fps_mode','passthrough','-enc_time_base','1:250','-video_track_timescale','250','-movflags','+faststart',str(out)],check=True)
  out.with_suffix('.frames.json').write_text(json.dumps({'record_sha256':hashlib.sha256(record.read_bytes()).hexdigest(),'seed':seed,'plan':plan,'tick_s':TICK,'intro_s':3.0,'intro_source_raw_index':0,'outro_s':3.0,'outro_source_raw_index':len(rows)-1,'main_view':'active native first-person camera (recorded head/wrist selection)','frames':manifest},indent=2)+'\n')
 finally:robot.close()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--record',type=Path,required=True);p.add_argument('--seed',type=int,required=True);p.add_argument('--plan',default='colder_room');p.add_argument('--out',type=Path,required=True);p.add_argument('--pregrasp',action='store_true');p.add_argument('--evidence-stills',action='store_true');a=p.parse_args()
 if a.pregrasp:stills(a.record,a.seed,a.out)
 elif a.evidence_stills:evidence_stills(a.record,a.seed,a.out)
 else:a.out.parent.mkdir(parents=True,exist_ok=True);render(a.record,a.seed,a.plan,a.out)

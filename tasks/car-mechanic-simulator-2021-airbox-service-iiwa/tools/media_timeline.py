'''Native render-after-recording timeline, no additional physics or hidden data in wrist inset.'''
import argparse,base64,gzip,hashlib,io,json,math,os,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image, ImageDraw, ImageFont, ImageOps
import numpy as np
from env.workshop import Workshop,ARM_JOINTS,FINGERS
from env.rules import GOALS,DEADLINE,OFFER_DEADLINE
from env.visuals import LIME,BRASS
W,H=1280,720;FPS=12;RECT=(942,132,291,166)
CACHE_DIR=Path(os.environ["GAME2SIM_MEDIA_CACHE"]) if os.environ.get("GAME2SIM_MEDIA_CACHE") else None
CACHE_COUNTS={"native":0,"identical_record_cache":0}
def hashb(b):return hashlib.sha256(b).hexdigest()
def raw_digest(record):
    h=hashlib.sha256()
    with gzip.open(record,'rb') as src:
        for b in iter(lambda:src.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def restore(a,s,goals):
    for j,v in zip(ARM_JOINTS+FINGERS,s['joints']):a.call('resetJointState',a.tool,j,v[0],v[1])
    byname={x['name']:b for b,x in a.parts.items()}
    for name,(pos,ori) in s['poses'].items():
        a.call('resetBasePositionAndOrientation',byname[name],pos,ori);vel,ang=s['velocities'][name];a.call('resetBaseVelocity',byname[name],vel,ang)
    for name,v in s['button_joints'].items():a.call('resetJointState',a.buttons[name],0,v[0],v[1])
    for name,v in s['mechanism_joints'].items():a.call('resetJointState',a.mech.ids[name],0,v[0],v[1])
    # Restore only the viewer world's actual measured compliant poses, not a new trial.
    for tag,states in s['compliance_joints'].items():
        item=a.compliant[tag]
        for j,v in zip(item['joints'],states):a.call('resetJointState',item['body'],j,v[0],v[1])
    a.game.t=s['t'];a.game.locked=dict(s['locked']);a.game.goals=set(goals);a.game.completed=bool(s['source_score'])
    order=s['normal_order'];a.game.order_accepted=bool(order['accepted']);a.game.filter_examined=bool(order['examined']);a.game.credits=order['credits']
    for name,locked in s['locked'].items():a.call('changeVisualShape',a.mech.ids[name],0,rgbaColor=BRASS if locked else LIME)
    assert math.isclose(a.game.score,s['benchmark_score'],abs_tol=1e-9)
    assert np.allclose([a.camera(k)[2] for k in ('overview','wrist','shop')],[s['camera'][k][2] for k in ('overview','wrist','shop')])
    for k in ('overview','wrist','shop'):
        assert np.allclose(a.camera(k)[0],s['camera'][k][0],atol=1e-7) and np.allclose(a.camera(k)[1],s['camera'][k][1],atol=1e-7),k
    a.call('performCollisionDetection')
def render_frame(a,s,mode,parity=False,terminal_reason=None):
    im=Image.new('RGB',(W,H),(19,25,33));d=ImageDraw.Draw(im);fonts={n:ImageFont.load_default(n) for n in (16,20,22,30)}
    d.text((24,13),'CAR MECHANIC SIMULATOR 2021 / GAME2SIM',font=fonts[16],fill=(112,221,187));d.text((24,39),'KUKA LBR iiwa 14 R820 / Normal order',font=fonts[30],fill=(237,243,246))
    d.text((697,50),'QUALIFYING SPARE 92%' if mode=='win' else 'DIRECT TEST / NO SERVICE' if mode=='shortcut' else 'INDEPENDENT MODEL PLAY' if mode=='model' else 'UNDER-CONDITION SPARE 48%',font=fonts[20],fill=(249,190,86))
    d.text((1040,50),f'SOURCE {int(s["source_score"])}/1',font=fonts[20],fill=(112,221,187))
    # Identical win/loss prefix states are byte-identical in the actual 20Hz
    # record (including cameras, joints, contacts and object poses). Reuse
    # their native rendered pixels only on an exact full-state hash match.
    key=hashb(json.dumps({'seed':a.seed,'state':s},sort_keys=True,separators=(',',':')).encode())
    maincache=CACHE_DIR/f'{key}.rgb' if CACHE_DIR else None;wristcache=CACHE_DIR/f'{key}.jpg' if CACHE_DIR else None
    hit=bool(maincache and maincache.exists() and maincache.stat().st_size==512*320*3 and wristcache.exists() and wristcache.stat().st_size>1000);CACHE_COUNTS['identical_record_cache' if hit else 'native']+=1
    if hit:main=Image.frombytes('RGB',(512,320),maincache.read_bytes())
    else:
        main=Image.frombytes('RGBA',(512,320),a.rgb(512,320,'work')).convert('RGB')
        if maincache:maincache.write_bytes(main.tobytes())
    main=ImageOps.contain(main,(1190,528),Image.Resampling.LANCZOS);im.paste(main,(24+(1190-main.width)//2,91+(528-main.height)//2))
    d=ImageDraw.Draw(im);d.rectangle((930,99,1245,312),fill=(17,23,29),outline=(80,193,174),width=2);d.text((943,106),'MODEL VIEW / WRIST',font=fonts[16],fill=(112,221,187))
    # Exact wrist-only branch of Workshop.observe: avoid re-rendering the
    # unused overview in every video frame; at parity anchors independently
    # call the complete model-facing API and assert byte identity below.
    if hit:encoded=wristcache.read_bytes()
    else:
        rgba=a.rgb(512,320,'wrist');buf=io.BytesIO();Image.frombytes('RGBA',(512,320),rgba).convert('RGB').save(buf,'JPEG',quality=84);encoded=buf.getvalue()
        if wristcache:wristcache.write_bytes(encoded)
    native=Image.open(io.BytesIO(encoded)).convert('RGB');scaled=ImageOps.contain(native,(291,166),Image.Resampling.LANCZOS);im.paste(scaled,(942+(291-scaled.width)//2,132+(166-scaled.height)//2))
    d=ImageDraw.Draw(im)
    action=s['action'];action=action['tool'] if isinstance(action,dict) else action
    hood_deg=math.degrees(s['mechanism_joints']['hood'][0])
    seated=[o['condition'] for body,o in a.parts.items() if o['kind']=='filter' and a.filter_seated(body)]
    cond=str(seated[0])+"%" if len(seated)==1 else "NOT SEATED"
    elapsed=s['t'];remaining=max(0.,DEADLINE-elapsed)
    actual=float(s['benchmark_score'])
    d.rectangle((0,622,1280,720),fill=(15,21,27))
    d.text((24,631),f'CURRENT ACTION  {action.upper()}',font=fonts[20],fill=(237,243,246))
    order=s['normal_order'];status='FINISHED' if s['source_score'] else 'ACCEPTED' if order['accepted'] else 'OFFERED'
    inspected='EXAMINED' if order['examined'] else 'NOT EXAMINED'
    d.text((415,631),f'ORDER {status} / {inspected}',font=fonts[16],fill=(112,221,187))
    d.text((850,631),f'CREDITS {order["credits"]}',font=fonts[16],fill=(221,230,235))
    d.text((24,663),f'ELAPSED {elapsed:5.1f}s',font=fonts[16],fill=(221,230,235))
    d.text((24,685),f'{"OFFER" if not s["normal_order"]["accepted"] else "TIME LEFT"} {(max(0.,OFFER_DEADLINE-elapsed) if not s["normal_order"]["accepted"] else remaining):5.1f}s',font=fonts[16],fill=(221,230,235))
    d.text((245,663),f'SEATED FILTER  {cond}',font=fonts[20],fill=(112,221,187) if len(seated)==1 and seated[0]>=80 else (250,173,95))
    d.text((245,690),f'ORDER MINIMUM 80% / STOCK {a.conditions[0]}% & {a.conditions[1]}%',font=fonts[16],fill=(221,230,235))
    d.text((720,663),f'BONNET {hood_deg:.0f}°',font=fonts[20],fill=(221,230,235))
    d.text((720,690),f'SNAP RETAINERS {"ENGAGED" if all(s["locked"].values()) else "RELEASED/PARTIAL"}',font=fonts[16],fill=(221,230,235))
    d.text((1030,634),f'SCORE {actual:.1f}',font=fonts[22],fill=(112,221,187))
    d.rectangle((1030,667,1248,676),fill=(45,57,62))
    d.rectangle((1030,667,1030+round(218*actual/100),676),fill=(112,221,187))
    d.text((1030,688),f'{len(a.game.goals)}/{len(GOALS)} SERVICE STEPS',font=fonts[16],fill=(221,230,235))
    if terminal_reason:
        d.rounded_rectangle((175,204,850,470),radius=12,fill=(15,21,27),outline=(70,91,95),width=2)
        col=(112,221,187) if s['source_score'] else (248,177,92)
        d.text((211,230),'WORK ORDER FINISHED' if s['source_score'] else 'WORK ORDER NOT FINISHED',font=fonts[30],fill=col)
        d.text((211,285),terminal_reason,font=fonts[20],fill=(237,243,246))
        d.text((211,327),f'Final seated filter: {cond} · Minimum 80%',font=fonts[20],fill=(237,243,246))
        d.text((211,363),f'{len(a.game.goals)}/{len(GOALS)} steps · Score {actual:.1f} / 100',font=fonts[20],fill=(237,243,246))
        d.text((211,400),f'Elapsed {elapsed:.1f}s · Credit balance {order["credits"]}',font=fonts[20],fill=(237,243,246))
    info=None
    if parity:
        assert base64.b64decode(a.observe()['images_jpeg_base64']['wrist'])==encoded
        canvas=Image.new('RGB',(291,166),(17,23,29));canvas.paste(scaled,((291-scaled.width)//2,(166-scaled.height)//2));actual=im.crop((942,132,1233,298));assert canvas.tobytes()==actual.tobytes()
        info={'t':s['t'],'held':s['held'],'native_jpeg_sha256':hashb(encoded),'native_RGB_sha256':hashb(native.tobytes()),'canvas_sha256':hashb(canvas.tobytes()),'canvas_size':canvas.size,'native_contained_size':scaled.size,'exact_canvas_pixel_equality':True,'stretched_rejected':native.resize((291,166),Image.Resampling.LANCZOS).tobytes()!=canvas.tobytes()}
        assert info['stretched_rejected'];return im,info,canvas
    return im,info,None
def video(record,mode,out,seed=81):
    if CACHE_DIR:CACHE_DIR.mkdir(parents=True,exist_ok=True)
    # First scan keeps only timestamps/events and held-state flags, not
    # millions of per-contact values. The second scan renders selected exact
    # recorded states with at most one native frame live in heap.
    offsets=[];events=[];held_i=None
    with gzip.open(record,'rt') as rd:
        for i,line in enumerate(rd):
            s=json.loads(line);offsets.append(s['t']);events.extend(s['events'])
            if held_i is None and s['held']==['lid']:held_i=i
    end=offsets[-1];assert offsets[0]==0
    final_event=next((e["event"] for e in reversed(events) if e["event"] in ("order_complete","under_condition_submission","incomplete_assembly_submission","benchmark_timeout")),None)
    reason={"order_complete":"Physical service and condition accepted","under_condition_submission":"Installed condition below order minimum","incomplete_assembly_submission":"Assembly or bonnet/retainers incomplete","benchmark_timeout":"Service time expired",None:"Independent model stopped without finishing"}[final_event]
    critical=[e['t'] for e in events if e['event']!='command' or e.get('tool') in ('grasp','release')]
    press_t=next((e['t'] for e in events if e['event']=='control_pressed'),None)
    if mode=='model' and held_i is None:
        # Model trials may end before any press/grasp. Use two actual native
        # camera ticks, never synthesize a successful contact or source event.
        i=max(1,min(len(offsets)-2,next((j for j,t in enumerate(offsets) if press_t is not None and t>=press_t),len(offsets)//2)))
        before_i=max((j for j,t in enumerate(offsets[:i]) if t<=offsets[i]-.45),default=0)
        anchors={before_i,i};dense_events=[offsets[i]]
    elif mode=='shortcut':
        assert held_i is None and press_t is not None
        press_i=next(i for i,t in enumerate(offsets) if t>=press_t)
        before_i=max(i for i,t in enumerate(offsets[:press_i]) if t<=offsets[press_i]-.45)
        anchors={before_i,press_i};dense_events=[press_t]
    else:
        assert held_i is not None
        before_i=max(i for i,t in enumerate(offsets[:held_i]) if t<=offsets[held_i]-.45)
        anchors={before_i,held_i}
        dense_events=[offsets[held_i]]+[e['t'] for e in events if e['event']=='control_pressed']
    def dense(t):return any(v-.35<=t<=v+.35 for v in dense_events)
    selected={0,len(offsets)-1};last=0.;critical_times=set(critical)
    for i,t in enumerate(offsets[1:-1],1):
        previous=offsets[i-1]
        cross=any(previous<b<=t for b in critical_times)
        if i in anchors or cross or (dense(t) and t-last>=.1-1e-6) or t-last>=.5-1e-6:
            selected.add(i);last=t
    ff=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1280x720','-framerate',str(FPS),'-i','-','-an','-c:v','libx264','-threads','1','-pix_fmt','yuv420p','-preset','fast','-crf','23','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    a=Workshop(seed);goals=set();idx=0;lastimage=None;laststate=None;intervals=[];proofs=[];canvases=[];outcount=0;ideal_output=0.
    try:
        with gzip.open(record,'rt') as rd:
          for i,line in enumerate(rd):
            s=json.loads(line)
            goals.update(e['event'] for e in s['events'] if e['event'] in GOALS)
            if i not in selected:continue
            restore(a,s,goals)
            im,info,canvas=render_frame(a,s,mode,i in anchors,terminal_reason=reason if i==len(offsets)-1 else None)
            if info:proofs.append(info);canvases.append(canvas)
            if lastimage is not None:
                lo,hi=laststate['t'],s['t'];speed=1 if any(max(lo,v-2)<min(hi,v+.5) for v in critical) else 3;duration=(hi-lo)/speed
                d=ImageDraw.Draw(lastimage);d.text((697,20),f'Seed {seed} / sim {lo:.2f}–{hi:.2f}s / {speed}x',font=ImageFont.load_default(20),fill=(227,231,236));ideal_output+=FPS*duration;n=max(0,round(ideal_output)-outcount);buf=lastimage.tobytes()
                for _ in range(n):ff.stdin.write(buf)
                intervals.append({'sim_from':lo,'sim_to':hi,'speed':speed,'frames':n});outcount+=n
            lastimage,laststate=im,s
        d=ImageDraw.Draw(lastimage);d.text((697,20),f'Seed {seed} / sim {end:.2f}s / terminal',font=ImageFont.load_default(20),fill=(227,231,236));buf=lastimage.tobytes();hold=18
        for _ in range(hold):ff.stdin.write(buf)
        outcount+=hold
    finally:a.close();ff.stdin.close();assert ff.wait()==0
    assert len(proofs)==2; distinct=canvases[0].tobytes()!=canvases[1].tobytes();assert distinct or mode=='model';assert intervals[0]['sim_from']==0 and intervals[-1]['sim_to']==end and all(x['sim_to']==y['sim_from'] for x,y in zip(intervals,intervals[1:]));
    for p in proofs:p['swapped_actual_tick_rejected']=distinct
    result={'record_sha256':hashb(record.read_bytes()),'record_uncompressed_sha256':raw_digest(record),'mode':mode,'seed':seed,'actual_recorded_state_frames':len(selected),'native_render_cache_counts':dict(CACHE_COUNTS),'sampling_cadence_policy':{'dense_key_contact':.1,'other':'all actual event timestamps and <=0.5 s gap fill'},'dense_events':dense_events,'normal_speed_window_seconds':[-2,.5],'sim_seconds':end,'output_fps':FPS,'output_frames':outcount,'expected_video_duration':outcount/FPS,'terminal_hold_frames':hold,'all_sim_intervals_accounted_for':True,'intervals':intervals,'parity':proofs,'native_video_sha256':hashb(out.read_bytes())};out.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n');print(mode,len(selected),end,outcount/FPS)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('record',type=Path);p.add_argument('mode',choices=('win','lose','shortcut','model'));p.add_argument('out',type=Path);p.add_argument('--seed',type=int,default=81);a=p.parse_args();video(a.record,a.mode,a.out,a.seed)

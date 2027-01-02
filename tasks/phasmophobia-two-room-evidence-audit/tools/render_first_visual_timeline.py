"""Report.md review clips: original physics states, exact 1x material windows."""
import argparse, bisect, gzip, hashlib, json, subprocess, tempfile, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from env.physics import FieldRobot
from review_layout import PLAYER_VIEWPORT, MODEL_VIEWPORT, WRIST_VIEWPORT, draw

EVENTS = {'grip_contact','grip_contact_lost','instrument_deployed','survey_sample','evidence_observed','journal_selected','identified','unsolved'}
TICK=0.004
NORMAL_STRIDE=3
FAST_STRIDE=24

def timing(rows,normal_stride=NORMAL_STRIDE):
    ticks=[round(r['t']/TICK) for r in rows]
    terminal=ticks[-1]; raw_events=[(round(e['t']/TICK),j,e['event']) for j,r in enumerate(rows) for e in r['events'] if e['event'] in EVENTS]
    spans=[]
    mandatory={0,len(rows)-1}
    for t,j,event in raw_events:
        lo=max(0,bisect.bisect_right(ticks,t-500)-1)
        hi=min(len(rows)-1,bisect.bisect_left(ticks,t+125))
        spans.append((lo,hi))
        mandatory.update((lo,hi,j,max(0,j-1)))
    # Merge overlapping exact material windows, so every interval remains 1x.
    merged=[]
    for lo,hi in sorted(spans):
        if merged and lo<=merged[-1][1]:merged[-1][1]=max(merged[-1][1],hi)
        else:merged.append([lo,hi])
    boundaries=sorted(mandatory)
    meta=[]; i=0; video_tick=0
    while i<len(rows)-1:
        normal=any(lo<=i<hi for lo,hi in merged)
        step=normal_stride if normal else FAST_STRIDE
        nxt=min(len(rows)-1,i+step)
        j=bisect.bisect_right(boundaries,i)
        if j<len(boundaries):nxt=min(nxt,boundaries[j])
        delta=ticks[nxt]-ticks[i]
        assert delta>0,(i,nxt)
        duration=delta if normal else max(1,round(delta/8))
        meta.append((i,video_tick,duration,round(delta/duration,2),normal))
        video_tick+=duration;i=nxt
    meta.append((i,video_tick,500,0.,False))
    return meta,[(ticks[a],ticks[b]) for a,b in merged],raw_events

def render(record,seed,plan,out,preview=False):
    # Only retain scheduling metadata in RAM; full exact states are streamed a second time.
    with gzip.open(record,"rt") as src:
        rows=[]
        for line in src:
            frame=json.loads(line)
            if preview and frame["t"]>5.:break
            rows.append({"t":frame["t"], "events":frame["events"]})
    normal_stride=3 if plan=="colder_room" else 4
    schedule,windows,events=timing(rows,normal_stride)
    m=FieldRobot(seed)
    cam=m.mj.MjvCamera();m.mj.mjv_defaultCamera(cam);cam.elevation=-27;cam.distance=1.6
    out=Path(out).resolve();out.parent.mkdir(parents=True,exist_ok=True)
    manifest=[];last=0;latest='Collect evidence before choosing a ghost'
    try:
        with tempfile.TemporaryDirectory(prefix='review-frames-',dir=out.parent) as dd, gzip.open(record,'rt') as source:
            p=Path(dd); concat=[]; last_loaded=-1
            for n,(i,pts,duration,speed,normal) in enumerate(schedule):
                while last_loaded<i:
                    row=json.loads(next(source));last_loaded+=1
                for prior in rows[last:i+1]:
                    for e in prior['events']:
                        if e['event']=='grip_contact':latest=f"Gripped {e['instrument']}"
                        if e['event']=='grip_contact_lost':latest=f"Released {e['instrument']}"
                        if e['event']=='survey_sample':latest=f"Room {e['room']}: {e['celsius']} C"
                        if e['event']=='instrument_deployed':latest=f"Placed {e['instrument']} in room {e['room']}"
                        if e['event']=='evidence_observed':latest=f"{e['instrument']} reading: {e['reading']}"
                        if e['event']=='journal_selected':latest=f"Physical journal: {e['choice']}"
                        if e['event'] in ('identified','unsolved'):latest=f"{e['event'].upper()}: {e['guess']}, corroborated={e['corroborated']}"
                last=i+1
                m.data.qpos[:]=row['qpos'];m.data.qvel[:]=row['qvel'];m.data.ctrl[:]=row['ctrl']
                m.update_displays(row['evidence']);m.mj.mj_forward(m.model,m.data)
                main=m.image(row['camera']);wrist=main if row['camera']=='wrist' else m.image('wrist')
                cam.lookat[:]=(*m.base,.80);cam.azimuth=30 if m.base[0]<=0 else 150
                # Reuse the native renderer/context; the external review inset is a
                # full player-side review view from the same live renderer, not a second render engine.
                m.renderer.update_scene(m.data,camera=cam)
                overview=m.renderer.render().copy()
                im=draw(main,wrist,overview,row,seed,plan,f'{speed:g}',latest)
                path=p/f'{n:05}.png';im.save(path,compress_level=1)
                concat += [f"file '{path.name}'", "option framerate 250", f"duration {duration*TICK:.3f}"]
                def ch(roi):
                    x,y,w,h=roi; return hashlib.sha256(im.crop((x,y,x+w,y+h)).tobytes()).hexdigest()
                manifest.append({'video_frame':n,'recorded_state':i,'sim_time_s':row['t'],'presentation_tick':pts,
                                 'duration_ticks':duration,'speed':speed,'material_window':normal,'model_camera':row['camera'],
                                 'player_context_rgb_sha256':hashlib.sha256(overview.tobytes()).hexdigest(),'player_context_inset_sha256':ch(PLAYER_VIEWPORT),
                                 'native_rgb_sha256':hashlib.sha256(main.tobytes()).hexdigest(),'wrist_rgb_sha256':hashlib.sha256(wrist.tobytes()).hexdigest(),
                                 'model_inset_sha256':ch(MODEL_VIEWPORT),'wrist_inset_sha256':ch(WRIST_VIEWPORT),
                                 'hud':{'plan':plan,'seed':seed,'score':row['score'],'act':row['act'],'deployed':len(row['deployed']),'latest_event':latest}})
                if n%50==0:print(f'{out.name}: {n}/{len(schedule)}',flush=True)
            # Final duplicate establishes the held terminal state's complete duration.
            concat += [f"file '{path.name}'","option framerate 250"]
            (p/'timeline.ffconcat').write_text("ffconcat version 1.0\n"+"\n".join(concat)+"\n")
            subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(p/'timeline.ffconcat'),
                            '-an','-c:v','libx264','-crf','24','-preset','ultrafast','-threads','2','-pix_fmt','yuv420p',
                            '-fps_mode','passthrough','-enc_time_base','1:250','-video_track_timescale','250','-movflags','+faststart',str(out)],check=True)
        out.with_suffix('.frames.json').write_text(json.dumps({'seed':seed,'plan':plan,'tick_seconds':TICK,'api_size':[640,480],
            'player_context_viewport':PLAYER_VIEWPORT,'model_viewport':MODEL_VIEWPORT,'wrist_viewport':WRIST_VIEWPORT,'material_windows_ticks':windows,'material_events':events,
            'frames':manifest},indent=2)+'\n')
        print(out,len(schedule),'states rendered',flush=True)
    finally:
        m.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--record', type=Path,required=True);p.add_argument('--plan',required=True);p.add_argument('--seed',type=int,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--preview',action='store_true')
    a=p.parse_args();render(a.record,a.seed,a.plan,a.out,a.preview)

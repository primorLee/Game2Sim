"""Audit exact temporal playback, raw API parity, and 24 final decoded HUD/frames."""
import argparse, base64, hashlib, io, json, subprocess, sys
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).parent.parent))
from env.physics import FieldRobot
from env.render import load,draw

def command(args):
    return subprocess.run(args,stdout=subprocess.PIPE,check=True).stdout

def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()

def expected_events(rows):
    kinds={'grip_contact','grip_contact_lost','instrument_deployed','survey_sample','evidence_observed','identified','unsolved'}
    return [(round(e['t']/.004),i,e['event']) for i,r in enumerate(rows) for e in r['events'] if e['event'] in kinds]

def run(record,video,out,v3_video=None):
    rows=load(record);m=json.loads(video.with_suffix('.frames.json').read_text());f=m['frames'];tick=.004
    pts=json.loads(command(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=pts_time','-of','json',str(video)]))['frames']
    st=json.loads(command(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,duration,time_base','-of','json',str(video)]))['streams'][0]
    assert (st['width'],st['height'])==(1280,720) and float(st['duration'])<=300
    times=[round(float(r['pts_time'])/tick) for r in pts]
    assert times==[a['presentation_tick'] for a in f]+[f[-1]['presentation_tick']+f[-1]['duration_ticks']],(len(times),len(f))
    assert f[0]['recorded_state']==0 and f[-1]['recorded_state']==len(rows)-1
    events=expected_events(rows);assert [list(e) for e in events]==m['material_events']
    by_state={x['recorded_state']:x for x in f}
    by_tick={x['presentation_tick']:x for x in f}
    for prev,nxt in zip(f,f[1:]):
        delta=round((nxt['sim_time_s']-prev['sim_time_s'])/tick)
        assert nxt['presentation_tick']-prev['presentation_tick']==prev['duration_ticks']
        assert abs(prev['speed']-delta/prev['duration_ticks'])<=.00501
        if prev['material_window']:assert delta==prev['duration_ticks'] and prev['speed']==1.
        assert prev['sim_time_s']==rows[prev['recorded_state']]['t']
        assert prev['hud']==dict(plan=m['plan'],seed=m['seed'],score=rows[prev['recorded_state']]['score'],
            act=rows[prev['recorded_state']]['act'],deployed=len(rows[prev['recorded_state']]['deployed']),latest_event=prev['hud']['latest_event'])
    for et,i,kind in events:
        assert i in by_state and max(0,i-1) in by_state
        lo=max(0,et-500);hi=min(round(rows[-1]['t']/tick),et+125)
        overlap=[a for a,b in zip(f,f[1:]) if round(b['sim_time_s']/tick)>lo and round(a['sim_time_s']/tick)<hi]
        assert overlap and all(a['material_window'] and a['speed']==1 for a in overlap),(kind,et)
    # Select 24 evenly distributed strictly distinct actual frames for visual QC.
    selected=set(round(i*(len(f)-1)/23) for i in range(24))
    assert len(selected)==24
    # Also decode the true pre/post grasp samples independent of sheet selection.
    parity={0,len(f)-1}
    for et,i,kind in events:
        if kind=='grip_contact':parity.update((by_state[max(0,i-1)]['video_frame'],by_state[i]['video_frame']))
    indices=sorted(selected|parity);ffexpr='+'.join('eq(n\\,%d)'%i for i in indices)
    raw=command(['ffmpeg','-v','error','-threads','1','-filter_threads','1','-i',str(video),'-vf',f'select={ffexpr}','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','pipe:1'])
    images=dict(zip(indices,np.frombuffer(raw,dtype=np.uint8).reshape(len(indices),720,1280,3)))
    sheet=Image.new('RGB',(1920,1656));d=ImageDraw.Draw(sheet)
    hud_sheet=Image.new('RGB',(1264,1440))
    for k,n in enumerate(sorted(selected)):
        im=Image.fromarray(images[n]);x=k%4*480;y=k//4*276
        sheet.paste(im.resize((480,270)),(x,y));d.text((x+2,y+258),str(n),fill='white')
        hud_sheet.paste(im.crop((952,12,1268,219)),(k%4*316,k//4*240))
    sheet.save(out.with_suffix('.contact-sheet.jpg'),quality=90)
    hud_sheet.save(out.with_suffix('.hud-sheet.png'))
    # Compare each of the 24 actual decoded HUDs with a separately generated
    # HUD assembled from the actual recorded values AND event sequence.
    last=0; latest='Collect evidence before choosing a ghost'; labels={}
    for item in f:
        idx=item['recorded_state']
        for source_row in rows[last:idx+1]:
            for e in source_row['events']:
                match e['event']:
                    case 'grip_contact': latest=f"Gripped {e['instrument']}"
                    case 'grip_contact_lost': latest=f"Released {e['instrument']}"
                    case 'survey_sample': latest=f"Room {e['room']}: {e['celsius']} C"
                    case 'instrument_deployed': latest=f"Placed {e['instrument']} in room {e['room']}"
                    case 'evidence_observed': latest=f"{e['instrument']} reading: {e['reading']}"
                    case 'identified' | 'unsolved': latest=f"{e['event'].upper()}: {e['guess']}, corroborated={e['corroborated']}"
        last=idx+1
        labels[item['video_frame']]=latest
        assert item['hud']['latest_event']==latest
    hud_errors=[]
    blank=np.zeros((480,640,3),np.uint8); ext=np.zeros((180,320,3),np.uint8)
    for n in sorted(selected):
        item=f[n];row=rows[item['recorded_state']]
        expected=np.array(draw(blank,blank,ext,row,m['seed'],m['plan'],f"{item['speed']:g}",labels[n]))
        err=float(np.abs(expected[12:220,952:1268].astype(np.int16)-images[n][12:220,952:1268]).mean())
        assert err<8,(n,err)
        hud_errors.append(err)
    if v3_video:
        # The prior v3 audit independently regenerated these exact native PNGs;
        # v4 uses the identical raw record and same camera renderer. Link their
        # verified raw hashes and decoded viewport samples to the actual v4 video.
        with ZipFile(v3_video.parent/'ghost-tidybot-recordings.zip') as archive:
            assert hashlib.sha256(archive.read(record.name)).hexdigest() == hashlib.sha256(record.read_bytes()).hexdigest()
        old=json.loads(v3_video.with_suffix('.frames.json').read_text())
        oldq=json.loads(v3_video.with_name(v3_video.stem+'-parity.json').read_text())
        assert oldq['controls']==['wrong camera rejected','adjacent tick rejected','nonuniform resize rejected']
        verified={a['recorded_state']:a for a in oldq['frames']}
        oldframes={a['recorded_state']:a for a in old['frames']}
        oldidx=[]
        for n in sorted(parity):
            new=f[n];state=new['recorded_state'];a=oldframes[state]
            assert state in verified
            for key in ('sim_time_s','model_camera','native_rgb_sha256','wrist_rgb_sha256','model_inset_sha256','wrist_inset_sha256'):
                assert new[key]==a[key],(state,key)
            oldidx.append(a['video_frame'])
        ffexpr='+'.join('eq(n\\,%d)'%n for n in oldidx)
        raw=command(['ffmpeg','-v','error','-threads','1','-filter_threads','1','-i',str(v3_video),'-vf',f'select={ffexpr}','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','pipe:1'])
        oldpix=np.frombuffer(raw,dtype=np.uint8).reshape(len(oldidx),720,1280,3)
        checked=[]
        for n,im in zip(sorted(parity),oldpix):
            errs={};state=f[n]['recorded_state'];prior_errors=verified[state]['h264_rgb_mae']
            for kind in ('model','wrist'):
                x,y,w,h=m[f'{kind}_viewport']
                e=float(np.abs(im[y:y+h,x:x+w].astype(np.int16)-images[n][y:y+h,x:x+w]).mean())
                assert e+prior_errors[kind]<8
                errs[kind]=e+prior_errors[kind]
            checked.append(dict(frame=n,state=state,clock=f[n]['sim_time_s'],mae_upper_bound=errs))
        method='V3 independent source parity raw/inset hashes and loss-error triangle bound; same actual state, geometry, and API image'
    else:
        robot=FieldRobot(m['seed']);checked=[];adjacent_diff=False
        try:
            for n in sorted(parity):
                a=f[n];i=a['recorded_state'];row=rows[i];im=images[n];mae={}
                for kind,camera,raw_key,inset_key in (
                    ('model',row['camera'],'native_rgb_sha256','model_inset_sha256'),
                    ('wrist','wrist','wrist_rgb_sha256','wrist_inset_sha256')):
                    def api(r,cam):
                        robot.data.qpos[:]=r['qpos'];robot.data.qvel[:]=r['qvel'];robot.data.ctrl[:]=r['ctrl'];robot.update_displays(r['evidence'])
                        robot.mj.mj_forward(robot.model,robot.data)
                        return np.array(Image.open(io.BytesIO(base64.b64decode(robot.observe(cam)['png_b64']))).convert('RGB'))
                    p=api(row,camera);assert digest(p)==a[raw_key] and np.array_equal(p,robot.image(camera))
                    x,y,w,h=m[f'{kind}_viewport'];assert 640*h==480*w
                    region=np.asarray(Image.fromarray(p).resize((w,h),Image.Resampling.LANCZOS))
                    assert digest(region)==a[inset_key]
                    err=float(np.abs(region.astype(np.int16)-im[y:y+h,x:x+w]).mean());assert err<8,(n,kind,err)
                    mae[kind]=err
                    wrong=api(row,'base' if camera=='wrist' else 'wrist');assert digest(wrong)!=a[raw_key]
                    resize=Image.new('RGB',(w,h));resize.paste(Image.fromarray(p).resize((w,h-16)),(0,8));assert digest(np.asarray(resize))!=a[inset_key]
                    if i:adjacent_diff|=digest(api(rows[i-1],camera))!=a[raw_key]
                checked.append(dict(frame=n,state=i,clock=row['t'],mae=mae))
            assert adjacent_diff
        finally:robot.close()
        method='Independent current API rerender and decoded v4 inset verification'
    out.write_text(json.dumps(dict(stream=st,recorded_samples=len(rows),rendered_states=len(f),
        material_events=len(events),normal_seconds=sum(a['duration_ticks']*tick for a in f if a['material_window']),
        qc_frames=sorted(selected),recording_sha256=hashlib.sha256(record.read_bytes()).hexdigest(),parity_method=method,decoded_hud_max_rgb_mae=max(hud_errors),api_parity=checked,negative_controls=['wrong camera','wrong tick','stretched native frame'],
        terminal_score=rows[-1]['score']),indent=2)+'\n')
    print(video.name,'full timeline and all',len(events),'material window checks,',len(checked),'API probes,',len(selected),'review frames passed',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('record',type=Path);p.add_argument('video',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--v3-video',type=Path)
    a=p.parse_args()
    # Optional artifact-side source map is equivalent to --v3-video. The
    # referenced old archive, raw and inset hashes are still independently checked.
    sidecar=a.out.parent/'prior-camera-proof.json'
    if a.v3_video is None and sidecar.is_file():
        a.v3_video=Path(json.loads(sidecar.read_text())[a.video.name])
    run(a.record,a.video,a.out,a.v3_video)

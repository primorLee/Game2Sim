"""Encode only actual live camera samples, verify each against the native state recording."""
import argparse,gzip,hashlib,json,math,subprocess,tarfile,runpy
from contextlib import ExitStack
from pathlib import Path
from PIL import Image
from arctic_hud import encode_hud,durations
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(directory,recording,out,member=None,expected_sha=None):
    root=Path(directory)
    captures=[json.loads(v) for v in (root/'frames.jsonl').read_text().splitlines()]
    wanted={row['simulation_t'] for row in captures}
    raw={};last_reason=None
    # Authenticate the complete original compressed native recording first.
    # For wins this is the exact member of the verified official tar, not a
    # separately replayed state stream or reconstructed sequence.
    with ExitStack() as stack:
        if member:
            archive=stack.enter_context(tarfile.open(recording,'r'))
            compressed=stack.enter_context(archive.extractfile(member))
        else:
            compressed=stack.enter_context(Path(recording).open('rb'))
        original_sha=hashlib.file_digest(compressed,'sha256').hexdigest()
    if expected_sha:assert original_sha==expected_sha,(original_sha,expected_sha)
    with ExitStack() as stack:
        if member:
            archive=stack.enter_context(tarfile.open(recording,'r'))
            compressed=stack.enter_context(archive.extractfile(member))
        else:
            compressed=stack.enter_context(Path(recording).open('rb'))
        f=stack.enter_context(gzip.open(compressed,'rt'))
        for x in f:
            s=json.loads(x);t=s['t']
            ev=sorted(e['event'] for e in s['events'] if e['event']!='command')
            for reason in ev:
                if reason in ('work_order_completed','wrong_finish_submission','incomplete_submission','timeout'):last_reason=reason
            if t not in wanted:continue
            key=(t,sha(json.dumps(s['soft_nodes'],sort_keys=True).encode()))
            raw.setdefault(key,[]).append(dict(t=t,score=s['benchmark_score'],held=tuple(sorted(s['held'])),events=sorted(set(ev)),completed=bool(s['source_score']),
                 trash=len(s['trash']),stains=len(s['stains']),paint=len(s['paint']),dust_cleaned=bool(s['vacuum_physical']['dust_cleaned']),vacuum_on=bool(s['vacuum_physical']['motor_on']),terminal_reason=last_reason))
    assert len(captures)>50 and captures[0]['simulation_t']==0
    matches=[]
    for row in captures:
        path=root/row['frame'];assert sha(path.read_bytes())==row['composed_sha256']
        assert Image.open(path).size==(1280,720)
        matched=[a for a in raw[(row['simulation_t'],row['soft_mesh_sha256'])]
                 if (a['score'],a['held'],a['events'],a['completed'],a['dust_cleaned'],a['vacuum_on'])==(row['score'],tuple(row['held']),row['events'],row['completed'],row['dust_cleaned'],row['vacuum_on'])]
        assert matched,(row['simulation_t'],row['events'])
        matches.append(matched[-1])
    assert 'trial_end' in captures[-1]['events']
    assert matches[-1]['terminal_reason'] in ('work_order_completed','wrong_finish_submission','incomplete_submission','timeout'),matches[-1]
    rules=runpy.run_path(str(Path(__file__).resolve().parents[1]/'env/rules.py'))
    deadline=float(rules['SIM_LIMIT']);factor=float(rules.get('TIME_FACTOR',1.))
    rate=max(2,math.ceil(captures[-1]['simulation_t']/230));counts=durations(captures,rate)
    receipts=root/'hud-source-receipts.jsonl'
    command=['ffmpeg','-v','error','-y','-f','image2pipe','-vcodec','mjpeg','-framerate','24','-i','pipe:0','-vf',f"drawtext=text='PLAYBACK {rate}x':fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:x=1100:y=5:fontsize=14:fontcolor=white",'-c:v','libx264','-pix_fmt','yuv420p','-threads','1','-preset','veryfast','-crf','23','-movflags','+faststart',str(out)]
    process=subprocess.Popen(command,stdin=subprocess.PIPE)
    try:
        with receipts.open('w') as rec:
            for i,(row,meta,n) in enumerate(zip(captures,matches,counts)):
                path=root/row['frame']
                with Image.open(path) as im:jpeg=encode_hud(im,meta,deadline,factor,'trial_end' in row['events'])
                rec.write(json.dumps(dict(source_name=row['frame'],source_original_sha256=row['composed_sha256'],derived_jpeg_sha256=sha(jpeg),native_state=meta,
                    input_camera_band_unchanged_before_encoding=True,physical_limit_s=deadline,time_factor=factor,video_frame_repeats=n),sort_keys=True)+'\n')
                for _ in range(n):process.stdin.write(jpeg)
        process.stdin.close();assert process.wait()==0
    except BaseException:
        process.kill();process.wait();raise
    receipt_asset=Path(out).with_name(Path(out).stem+'-hud-native-receipts.json.gz')
    receipt_asset.write_bytes(gzip.compress(receipts.read_bytes(),compresslevel=6,mtime=0))
    assert gzip.decompress(receipt_asset.read_bytes())==receipts.read_bytes()
    prob=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=width,height,codec_name','-show_entries','format=duration','-of','json',str(out)]))
    assert prob['streams'][0]['width']==1280 and prob['streams'][0]['height']==720
    assert float(prob['format']['duration'])<300,prob
    return {'samples_matched_native_mesh_and_score':len(captures),'simulation_seconds':captures[-1]['simulation_t'],
            'terminal_score':captures[-1]['score'],'terminal_completed':captures[-1]['completed'],'replay_rate':rate,
            'video_sha256':sha(Path(out).read_bytes()),'ffprobe':prob,'source_recording_sha256':original_sha,'source_recording_member':member,'live_capture_frame_manifest_sha256':sha((root/'frames.jsonl').read_bytes()),'hud_source_receipts_sha256':sha(receipts.read_bytes()),'hud_receipt_asset':receipt_asset.name,'hud_receipt_asset_sha256':sha(receipt_asset.read_bytes()),'exact_native_terminal_reason':matches[-1]['terminal_reason'],'video_frames_from_authenticated_capture':sum(counts),'physical_limit_s':deadline,'game_time_factor':factor}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('frames');p.add_argument('recording');p.add_argument('out');p.add_argument('--member');p.add_argument('--sha');a=p.parse_args()
    print(json.dumps(encode(a.frames,a.recording,a.out,a.member,a.sha),indent=2))

"""Verify actual 720p video timeline and native source camera replays."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.render_review import FieldRobot,raw_record,restore,sha,compose
import numpy as np
def run(record,video,manifest,out,check_native=False):
 a=json.loads(manifest.read_text());frames=a["frames"];tick=a["tick_s"]
 assert hashlib.file_digest(record.open('rb'),'sha256').hexdigest()==a["record_sha256"]
 probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height,time_base,duration,nb_frames","-show_entries","frame=best_effort_timestamp","-of","json",str(video)],text=True))
 stream=probe["streams"][0];assert int(stream["width"])>=1280 and int(stream["height"])>=720
 pts=[int(x["best_effort_timestamp"]) for x in probe["frames"]]
 num,den=map(int,stream["time_base"].split("/"));assert abs(num/den-tick)<1e-9
 first_intro=round(a.get("intro_s",0)/tick);outro=round(a.get("outro_s",0)/tick)
 expected=[0]+[x["pts_tick"] for x in frames]
 end_actual=frames[-1]["pts_tick"]+frames[-1]["duration_ticks"]
 expected.extend([end_actual,end_actual+outro])
 assert pts==expected,(len(pts),len(expected),pts[:5],expected[:5],pts[-5:],expected[-5:])
 assert float(stream["duration"])<=300,stream["duration"]
 assert abs(float(stream["duration"])-(end_actual+outro)*tick)<=.02
 native=[];hud_checks=[]
 if check_native:
  indices=[0,len(frames)//4,len(frames)//2,len(frames)*3//4,len(frames)-1]
  items={frames[i]["raw_index"]:frames[i] for i in indices}
  # Decode actual H.264 video frames (intro occupies packet/frame index0).
  # Compare a fresh HUD render from raw state, never an assumed score.
  numbers=[i+1 for i in indices];filt='+'.join(f'eq(n\\,{i})' for i in numbers)
  decoded=subprocess.check_output(['ffmpeg','-v','error','-threads','1','-i',str(video),'-vf','select='+filt,'-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-'])
  decoded=np.frombuffer(decoded,dtype=np.uint8).reshape(len(indices),720,1280,3)
  vidframes={frames[i]['raw_index']:decoded[k] for k,i in enumerate(indices)}
  m=FieldRobot(a["seed"])
  try:
   for j,row in raw_record(record,set(items)):
    restore(m,row);head=m.camera_rgb("head");wrist=m.camera_rgb("wrist")
    expected_rgb=items[j]["source_rgb_sha256"]
    same_head=sha(head)==expected_rgb["head"];same_wrist=sha(wrist)==expected_rgb["wrist"]
    native.append(dict(raw_index=j,actual_native_head_sha256=sha(head),actual_native_wrist_sha256=sha(wrist),matches_manifest_head=same_head,matches_manifest_wrist=same_wrist))
    blank=np.zeros((480,640,3),np.uint8)
    expected_hud,_=compose(head,blank,wrist,row,a['plan'],a['seed'],items[j]['speed'])
    main=head if row['camera']=='head' else wrist
    x,y,x2,y2=(968,12,1268,690) if main.shape[0]>main.shape[1] else (952,12,1268,219)
    oracle=np.asarray(expected_hud)[y:y2,x:x2].astype(np.float32);observed=vidframes[j][y:y2,x:x2].astype(np.float32)
    diff=np.abs(oracle-observed);mae=float(diff.mean())
    # H.264 YUV420 is lossy, especially on colored text edges. Qualify
    # the whole real HUD and a foreground-only check, not exact pixels.
    foreground=oracle.max(axis=2)>110;fg_mae=float(diff[foreground].mean())
    hud_checks.append(dict(raw_index=j,video_frame=items[j]['frame']+1,raw_score=row['score'],raw_camera=row['camera'],raw_action=row['act'],actual_decoded_hud_mae=mae,actual_decoded_foreground_mae=fg_mae,passed=mae<7.0 and fg_mae<35.0))
   assert len(native)==len(items) and all(x["matches_manifest_head"] and x["matches_manifest_wrist"] for x in native)
   assert len(hud_checks)==len(items) and all(x["passed"] for x in hud_checks),hud_checks
  finally:m.close()
 report=dict(video=video.name,video_sha256=hashlib.file_digest(video.open('rb'),'sha256').hexdigest(),width=int(stream["width"]),height=int(stream["height"]),duration_s=float(stream["duration"]),actual_frame_count=len(pts),expected_frame_count=len(expected),exact_packet_timeline=True,exact_raw_record_sha256=a["record_sha256"],native_rechecked_frames=native,actual_decoded_hud_checks=hud_checks,main_view=a["main_view"],intro_actual_source_index=a["intro_source_raw_index"],outro_actual_source_index=a["outro_source_raw_index"])
 out.write_text(json.dumps(report,indent=2)+'\n');print(report)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('record',type=Path);p.add_argument('video',type=Path);p.add_argument('manifest',type=Path);p.add_argument('out',type=Path);p.add_argument('--native',action='store_true');a=p.parse_args();run(a.record,a.video,a.manifest,a.out,a.native)

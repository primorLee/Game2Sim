"""Independently decode current native H.264 HUDs and compare to exact raw physical/event states."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from review_layout import draw
def main():
 p=argparse.ArgumentParser();p.add_argument('record',type=Path);p.add_argument('video',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 m=json.loads(a.video.with_suffix('.frames.json').read_text());frames=m['frames']
 needed={x['recorded_state']:x for x in frames};actual={};latest='Collect evidence before choosing a ghost'
 with gzip.open(a.record,'rt') as stream:
  for i,line in enumerate(stream):
   r=json.loads(line)
   for e in r['events']:
    k=e['event']
    if k=='grip_contact':latest=f"Gripped {e['instrument']}"
    elif k=='grip_contact_lost':latest=f"Released {e['instrument']}"
    elif k=='survey_sample':latest=f"Room {e['room']}: {e['celsius']} C"
    elif k=='instrument_deployed':latest=f"Placed {e['instrument']} in room {e['room']}"
    elif k=='evidence_observed':latest=f"{e['instrument']} reading: {e['reading']}"
    elif k=='journal_selected':latest=f"Physical journal: {e['choice']}"
    elif k in ('identified','unsolved'):latest=f"{k.upper()}: {e['guess']}, corroborated={e['corroborated']}"
   if i in needed:
    x=needed[i]
    assert x['hud']==dict(plan=m['plan'],seed=m['seed'],score=r['score'],act=r['act'],deployed=len(r['deployed']),latest_event=latest)
    actual[x['video_frame']]=(dict(t=r['t'],camera=r['camera'],score=r['score'],act=r['act'],survey=r['survey'],deployed=r['deployed'],evidence=r['evidence']),latest)
 idx={round(i*(len(frames)-1)/11) for i in range(12)}
 for _,i,k in m['material_events']:
  if k=='journal_selected':idx.add(needed[i]['video_frame'])
 idx=sorted(idx)
 expr='+'.join('eq(n\\,%d)'%n for n in idx)
 b=subprocess.check_output(['ffmpeg','-v','error','-threads','1','-filter_threads','1','-i',str(a.video),'-vf',f'select={expr},crop=316:208:952:12','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','pipe:1'])
 decoded=np.frombuffer(b,np.uint8).reshape(len(idx),208,316,3)
 blank=np.zeros((480,640,3),np.uint8);err=[]
 for n,im in zip(idx,decoded):
  r,label=actual[n];x=frames[n]
  expected=np.asarray(draw(blank,blank,blank,r,m['seed'],m['plan'],f"{x['speed']:g}",label))[12:220,952:1268]
  mae=float(np.abs(expected.astype(np.int16)-im.astype(np.int16)).mean())
  assert mae<8,(n,mae)
  err.append(dict(actual_decoded_frame=n,actual_recorded_state=x['recorded_state'],hud=x['hud'],rgb_mae=mae))
 result=dict(verified_all_manifest_huds=len(actual),checked_decoded_huds=len(err),maximum_rgb_mae=max(x['rgb_mae'] for x in err),frames=err)
 a.out.write_text(json.dumps(result,indent=2)+'\n');print('checked',len(err),'actual decoded HUDs, max RGB MAE',result['maximum_rgb_mae'])
if __name__=='__main__':main()

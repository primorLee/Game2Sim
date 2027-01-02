"""Validate freshly decoded presentation ticks and each actual physical material event from raw."""
import argparse,bisect,gzip,json,subprocess
from pathlib import Path
from render_first_visual_timeline import EVENTS,TICK
def main():
 p=argparse.ArgumentParser();p.add_argument('record',type=Path);p.add_argument('video',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 src=[]
 with gzip.open(a.record,'rt') as f:
  for l in f:
   r=json.loads(l);src.append((round(r['t']/TICK),r['events'],r['act'],r['score']))
 m=json.loads(a.video.with_suffix('.frames.json').read_text());rows=m['frames']
 v=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_streams','-show_entries','frame=pts:stream=time_base,width,height,codec_name,duration','-of','json',str(a.video)]))
 actual=[r['pts'] for r in v['frames']];expected=[r['presentation_tick'] for r in rows]
 assert v['streams'][0]['time_base']=='1/250' and actual[:len(expected)]==expected and len(actual)==len(expected)+1 and actual[-1]==expected[-1]+rows[-1]['duration_ticks']
 assert v['streams'][0]['width']==1280 and v['streams'][0]['height']==720 and v['streams'][0]['codec_name']=='h264'
 evs=[(round(e['t']/TICK),i,e['event']) for i,(_,events,*_) in enumerate(src) for e in events if e['event'] in EVENTS]
 assert [list(e) for e in evs]==m['material_events']
 assert any(e[2]=='journal_selected' for e in evs)
 assert rows[0]['recorded_state']==0 and rows[-1]['recorded_state']==len(src)-1
 by_state={r['recorded_state']:r for r in rows}
 for t,i,k in evs:
  assert i in by_state and max(0,i-1) in by_state
  lo=max(0,t-500);hi=min(src[-1][0],t+125)
  overlap=[x for j,x in enumerate(rows[:-1]) if src[rows[j+1]['recorded_state']][0]>lo and src[x['recorded_state']][0]<hi]
  assert overlap and all(x['material_window'] and x['speed']==1 for x in overlap),(t,i,k)
 report=dict(actual_recorded_frames=len(src),video_frames=len(rows),native_presentation_frames=len(actual),terminal_score=rows[-1]['hud']['score'],duration_s=float(v['streams'][0]['duration']),verified_all_material_events=len(evs),physical_journal_event_frames=[i for _,i,k in evs if k=='journal_selected'])
 a.out.write_text(json.dumps(report,indent=2)+'\n');print(report)
if __name__=='__main__':main()

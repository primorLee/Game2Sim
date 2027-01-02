"""Independent layout diversity and geometric support-target scan (no physics claim)."""
import argparse,hashlib,json,math
from pathlib import Path
from collections import Counter
from env.scene import build_layout,describe,STAGING_Y,ROOM_X,ROOM_Y,JOURNAL_Y,JOURNAL_X
from env.rules import case,KINDS
def run(out):
 rows=[]
 for seed in range(160):
  d=build_layout(seed);v=describe(seed)
  assert not v['problems'],(seed,v['problems'])
  vals=list(d['receiving'].values());mind=min(math.dist(a,b) for i,a in enumerate(vals) for b in vals[i+1:])
  assert mind>.50 and set(d['manifest'])=={0,1,2}
  assert all(-1.41<x<-1.39 and abs(y-STAGING_Y[d["manifest"].index(i)])<.02 for i,(x,y) in d['receiving'].items())
  # Shared physical stage station, room support and press target envelope;
  # actual model-specific reach and collision outcomes are in native trials.
  assert all(-2.30<y<1.98 for _,y in vals)
  assert all(-2.30<y<1.98 for y in ROOM_Y+JOURNAL_Y)
  active,ghost=case(seed)
  rows.append(dict(seed=seed,manifest=list(d['manifest']),hidden_case_for_diversity=[active,ghost],base=list(d['base']),minimum_staging_spacing_m=mind,layout_sha256=hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':')).encode()).hexdigest()))
 b=rows[:16]
 report=dict(scanned_layouts=len(rows),declared_layouts=len(b),unique_all=len({r['layout_sha256'] for r in rows}),declared_distinct_layouts=len({r['layout_sha256'] for r in b}),declared_manifest_counts={str(k):v for k,v in Counter(tuple(r['manifest']) for r in b).items()},declared_case_counts={str(k):v for k,v in Counter(tuple(r['hidden_case_for_diversity']) for r in b).items()},min_staging_spacing_m=min(r['minimum_staging_spacing_m'] for r in rows),layout_problems=0,scope='Shared layout geometry/diversity check only, not a native physical held-out trial',layouts=rows)
 assert report['unique_all']==160 and report['declared_distinct_layouts']==16
 out.write_text(json.dumps(report,indent=2)+'\n');print(report['declared_manifest_counts'],report['declared_case_counts'],report['min_staging_spacing_m'])
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('out',type=Path);a=ap.parse_args();run(a.out)

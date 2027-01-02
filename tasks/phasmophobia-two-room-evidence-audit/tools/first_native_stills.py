"""Unannotated exact camera states from the final first embodiment's actual winning capture."""
import argparse,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image
from env.physics import FieldRobot

def main():
 p=argparse.ArgumentParser();p.add_argument("--record",type=Path,required=True);a=p.parse_args()
 out=Path(__file__).resolve().parents[1]/"media";out.mkdir(exist_ok=True)
 rows=[]
 with gzip.open(a.record,"rt") as f:
  for line in f:
   x=json.loads(line); rows.append((x["t"],x.get("events",[]),x["grip_skus"]))
 events=[(i,e) for i,(t,ev,h) in enumerate(rows) for e in ev]
 def idx(event):
  return next(i for i,e in events if e["event"]==event)
 g=idx("grip_contact"); s=idx("survey_sample"); d=idx("instrument_deployed");j=idx("journal_selected")
 keys={i:label for i,label in [(0,"entry"),(max(0,g-12),"approach"),(max(0,g-6),"pre-grasp"),(g,"contact"),(s,"survey"),(d,"deployment"),(max(0,j-12),"journal-approach"),(j,"journal-press")]}
 m=FieldRobot(0)
 try:
  meta={}
  with gzip.open(a.record,"rt") as stream:
   for i,line in enumerate(stream):
    if i not in keys:continue
    x=json.loads(line);m.data.qpos[:]=x["qpos"];m.data.qvel[:]=x["qvel"];m.data.ctrl[:]=x["ctrl"]
    m.update_displays(x["evidence"]);m.mj.mj_forward(m.model,m.data)
    label=keys[i]
    for c in ("base","wrist"):
     path=out/f"first-{label}-{c}.png";Image.fromarray(m.image(c)).save(path)
     meta[path.name]={"seed":0,"actual_state_index":i,"sim_s":x["t"],"camera":c}
    if label in ("entry","survey","contact","journal-press"):
     path=out/f"first-{label}-review-overview.png";Image.fromarray(m.image("overview")).save(path)
     meta[path.name]={"seed":0,"actual_state_index":i,"sim_s":x["t"],"camera":"overview (review only)"}
  (out/"first-native-stills.json").write_text(json.dumps(meta,indent=2)+"\n")
 finally:m.close()
if __name__=="__main__":main()

"""Real native view before each task-specific physical contact, on current journal source."""
import bisect,gzip,hashlib,json,sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.physics import FieldRobot
folder=Path(__file__).resolve().parents[1]
rec=folder/'downloads/first-recordings/win-00.jsonl.gz'
out=folder/'media';out.mkdir(parents=True,exist_ok=True)
times=[];events={}
with gzip.open(rec,'rt') as f:
 for i,l in enumerate(f):
  r=json.loads(l);times.append(r['t'])
  for e in r['events']:
   if e['event']=='grip_contact':events.setdefault(e['instrument'],float(e['t']))
   if e['event']=='journal_selected':events.setdefault('journal',float(e['t']))
assert set(events)=={'thermometer','emf','book','journal'}
keys={}
for label,t in events.items():
 for delta in ((1.2,.8,.35) if label=='journal' else (.8,)):
  i=max(0,bisect.bisect_right(times,t-delta)-1);name=(label if delta==.8 else f'{label}-{int(delta*100):03}');keys[i]=(name,t,delta)
m=FieldRobot(0);meta={}
try:
 with gzip.open(rec,'rt') as f:
  for i,l in enumerate(f):
   if i not in keys:continue
   r=json.loads(l);label,t,delta=keys[i]
   m.data.qpos[:]=r['qpos'];m.data.qvel[:]=r['qvel'];m.data.ctrl[:]=r['ctrl'];m.update_displays(r['evidence']);m.mj.mj_forward(m.model,m.data)
   p=out/f'first-q10-{label}-native.png'
   Image.fromarray(m.image('wrist')).save(p)
   meta[label]=dict(file=p.name,seed=0,state=i,sim_time_s=r['t'],actual_contact_event_time_s=t,before_contact_s=round(t-r['t'],5),camera='wrist',png_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
finally:m.close()
p=out/'first-q10-native-manifest.json';p.write_text(json.dumps({'record':rec.name,'record_sha256':hashlib.sha256(rec.read_bytes()).hexdigest(),'views':meta},indent=2)+'\n')
print(p,meta)

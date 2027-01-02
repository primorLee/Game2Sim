"""Native camera time samples before the first actual grasp of each tool."""
import gzip,json,sys,bisect
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.physics import FieldRobot
folder=Path(__file__).resolve().parents[1]
rec=folder/'downloads/first-recordings/win-00.jsonl.gz';out=folder/'downloads/first-supplement';out.mkdir(parents=True,exist_ok=True)
times=[];first={}
with gzip.open(rec,'rt') as src:
 for i,line in enumerate(src):
  x=json.loads(line);times.append(x['t'])
  for e in x['events']:
   if e['event']=='grip_contact':first.setdefault(e['instrument'],x['t'])
keys={}
for label,t in first.items():
 for d in (2.0,1.5,1.0,.8,.6):
  i=max(0,bisect.bisect_right(times,t-d)-1);keys[i]=(label,d)
m=FieldRobot(0)
files=[]
try:
 with gzip.open(rec,'rt') as src:
  for i,line in enumerate(src):
   if i not in keys:continue
   x=json.loads(line);label,d=keys[i];m.data.qpos[:]=x['qpos'];m.data.qvel[:]=x['qvel'];m.data.ctrl[:]=x['ctrl'];m.update_displays(x['evidence']);m.mj.mj_forward(m.model,m.data)
   path=out/f'first-{label}-t{i:04}-wrist.png';Image.fromarray(m.image('wrist')).save(path)
   files.append({"file":path.name,"tool":label,"state":i,"t":x['t'],"before_contact_s":d,"camera":"wrist"})
finally:m.close()
sheet=Image.new('RGB',(960,((len(files)+2)//3)*265),(14,18,20));dr=ImageDraw.Draw(sheet)
for j,row in enumerate(files):
 x=(j%3)*320;y=(j//3)*265
 image=Image.open(out/row['file']).resize((320,240))
 sheet.paste(image,(x,y));dr.text((x+3,y+244),f"{row['tool']} raw t {row['t']:.3f} (state {row['state']})",fill=(245,245,245))
sheet.save(out/'first-approach-raw-contact-sheet.jpg',quality=87)
(out/'first-approach-samples.json').write_text(json.dumps(files,indent=2)+'\n')

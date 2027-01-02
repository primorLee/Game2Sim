"""Independent decoded H264 fidelity for the large game view and native wrist inset."""
import argparse,base64,gzip,hashlib,io,json,math,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image,ImageOps
import numpy as np
from env.workshop import Workshop
from env.rules import GOALS
from tools.media_timeline import restore,raw_digest
p=argparse.ArgumentParser();p.add_argument('record',type=Path);p.add_argument('video',type=Path);p.add_argument('timeline',type=Path);args=p.parse_args()
d=json.loads(args.timeline.read_text());seed=d.get("seed",81)
assert raw_digest(args.record)==d["record_uncompressed_sha256"]
assert hashlib.sha256(args.video.read_bytes()).hexdigest()==d["native_video_sha256"]
target={a["t"]:a for a in d["parity"]};query={};count=0
for interval in d["intervals"]:
 n=interval["frames"]
 if interval["sim_from"] in target:
  assert n>0
  query[interval["sim_from"]]=count+(n-1)//2
 count+=n
assert set(query)==set(target)
def score(a,b):
 delta=np.asarray(a,dtype=np.float32)-np.asarray(b,dtype=np.float32)
 return {"mae_8bit":float(abs(delta).mean()),"psnr_db":10*math.log10(255**2/float((delta**2).mean()))}
w=Workshop(seed);goals=set();samples=[]
try:
 for line in gzip.open(args.record,"rt"):
  s=json.loads(line);goals.update(e["event"] for e in s["events"] if e["event"] in GOALS)
  if s["t"] not in target:continue
  restore(w,s,goals)
  encoded=base64.b64decode(w.observe()["images_jpeg_base64"]["wrist"])
  assert hashlib.sha256(encoded).hexdigest()==target[s["t"]]["native_jpeg_sha256"]
  buf=subprocess.check_output(["ffmpeg","-v","error","-threads","1","-i",str(args.video),"-vf",f"select=eq(n\\,{query[s['t']]})","-vsync","vfr","-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"])
  assert len(buf)==1280*720*3
  frame=Image.frombytes("RGB",(1280,720),buf)
  wrist=ImageOps.contain(Image.open(io.BytesIO(encoded)).convert("RGB"),(291,166),Image.Resampling.LANCZOS)
  x=942+(291-wrist.width)//2;y=132+(166-wrist.height)//2
  wq=score(wrist,frame.crop((x,y,x+wrist.width,y+wrist.height)))
  main=ImageOps.contain(Image.frombytes("RGBA",(512,320),w.rgb(512,320,"work")).convert("RGB"),(1190,528),Image.Resampling.LANCZOS)
  x=24+(1190-main.width)//2;y=91+(528-main.height)//2
  # The right-side inset covers part of the large image; exclude it rather
  # than pretending the encoded composite is raw camera pixels.
  q=min(main.width,930-x)
  mq=score(main.crop((0,0,q,main.height)),frame.crop((x,y,x+q,y+main.height)))
  assert wq["mae_8bit"]<8 and wq["psnr_db"]>26 and mq["mae_8bit"]<8 and mq["psnr_db"]>26,(s["t"],wq,mq)
  samples.append({"sim_t":s["t"],"decoded_frame":query[s["t"]],"wrist":wq,"main_game_view":mq})
finally:w.close()
assert len(samples)==len(target)
print(json.dumps({"record_sha256":d["record_uncompressed_sha256"],"video_sha256":d["native_video_sha256"],"main_camera":"native external work-bay view","inset_camera":"native robot wrist API","same_TinyRenderer":True,"decoded_samples":samples},indent=2))

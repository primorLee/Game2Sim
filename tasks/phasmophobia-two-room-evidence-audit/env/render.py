"""Render recorded physical states: first-person, wrist, and whole robot views."""
import argparse,gzip,json,subprocess
from pathlib import Path
from env.physics import FieldRobot
WIDTH,HEIGHT=1280,720
FPS="125/6"
def load(path):
 with gzip.open(path,"rt") as f:return [json.loads(l) for l in f]

# Both publication renderers must take the model viewport from the same
# native 640x480 FieldRobot.image(camera) call that powers observe().
# Keep the separate review-only view and all labels outside either native feed.
MODEL_VIEWPORT=(16,12,928,696)
WRIST_VIEWPORT=(968,466,288,216)

def draw(im,wrist,whole,row,seed,plan,rate,latest):
 from PIL import Image,ImageDraw,ImageFont
 size=(640,480)
 if im.shape!=(size[1],size[0],3) or wrist.shape!=(size[1],size[0],3):
  raise ValueError("views must have the model API resolution and framing")
 canvas=Image.new("RGB",(WIDTH,HEIGHT),(16,22,24));d=ImageDraw.Draw(canvas)
 def txt(x,y,s,z=17,col=(236,241,232)):d.text((x,y),s,font=ImageFont.load_default(size=z),fill=col)
 def panel(arr,viewport):
  x,y,w,h=viewport
  if arr.shape[1]*h!=arr.shape[0]*w:raise ValueError("image aspect ratio mismatch")
  canvas.paste(Image.fromarray(arr).resize((w,h),Image.Resampling.LANCZOS),(x,y))
 def wrap(s,x,y,w=296,z=16,max_lines=2):
  f=ImageFont.load_default(size=z); words=s.split();line="";lines=[]
  for word in words:
   test=(line+" "+word).strip()
   if line and d.textlength(test,font=f)>w:lines.append(line);line=word
   else:line=test
  if line:lines.append(line)
  for i,line in enumerate(lines[:max_lines]):
   if i==max_lines-1 and len(lines)>max_lines:line+="…"
   txt(x,y+i*20,line,z)
 panel(im,MODEL_VIEWPORT)
 d.rounded_rectangle((952,12,1268,219),radius=8,fill=(27,36,39))
 txt(968,22,"TWO-ROOM INVESTIGATION",20)
 txt(968,48,f"Model viewport: native {row['camera']}",16,(158,222,197))
 txt(968,72,f"{plan} / seed {seed:02} / {rate}x",16)
 txt(968,96,f"Clock {row['t']:.2f}s | {len(row['deployed'])}/3 tools",16)
 txt(968,120,f"Identification score {row['score']} | {row['act']}",16)
 sv=row["survey"];ev=row["evidence"]
 wrap("Survey: "+(", ".join(f"{k} {v} C" for k,v in sv.items()) or "none"),968,144,max_lines=1)
 wrap("Evidence: "+(", ".join(f"{k} {v}" for k,v in ev.items()) or "waiting"),968,165,max_lines=1)
 wrap(latest,968,186,max_lines=1)
 txt(968,230,"EXTERNAL REVIEW CAMERA",16)
 panel(whole,(968,255,288,162))
 txt(968,437,"NATIVE WRIST CAMERA (4:3)",16)
 panel(wrist,WRIST_VIEWPORT)
 return canvas
def render(record,seed,plan,out):
 from PIL import Image
 rows=load(record);m=FieldRobot(seed)
 whole=m.mj.Renderer(m.model,height=180,width=320)
 cam=m.mj.MjvCamera();m.mj.mjv_defaultCamera(cam);cam.elevation=-45;cam.distance=2.6
 moments=[e["t"] for row in rows for e in row["events"] if e["event"] in ("evidence_observed","identified","unsolved")]
 out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
 cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size","1280x720","-framerate",FPS,"-i","-","-an","-c:v","libx264","-preset","fast","-crf","24","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE);i=last=0;latest="Collect evidence before choosing a ghost"
 try:
  while True:
   row=rows[i]
   for r in rows[last:i+1]:
    for e in r["events"]:
     if e["event"]=="survey_sample": latest=f"Room {e['room']}: {e['celsius']} C"
     if e["event"]=="instrument_deployed":latest=f"Placed {e['instrument']} in room {e['room']}"
     if e["event"]=="evidence_observed":latest=f"{e['instrument']} reading: {e['reading']}"
     if e["event"] in ("identified","unsolved"):latest=f"{e['event'].upper()}: {e['guess']}, corroborated={e['corroborated']}"
   last=i+1
   rate=1 if any(abs(row["t"]-t)<=1.3 for t in moments) else 5
   m.data.qpos[:]=row["qpos"];m.data.qvel[:]=row["qvel"];m.data.ctrl[:]=row["ctrl"]
   m.update_displays(row["evidence"]);m.mj.mj_forward(m.model,m.data)
   main=m.image(row["camera"]);wrist=main if row["camera"]=="wrist" else m.image("wrist")
   cam.lookat[:]=(*m.base,.64);cam.azimuth=90 if m.base[1]>0 else -90
   whole.update_scene(m.data,camera=cam)
   im=draw(main,wrist,whole.render(),row,seed,plan,rate,latest)
   if i==0:im.save(out.with_suffix(".png"))
   blob=im.tobytes();p.stdin.write(blob)
   if i==len(rows)-1:
    for _ in range(42):p.stdin.write(blob)
    break
   i=min(len(rows)-1,i+rate)
 finally:
  p.stdin.close();rc=p.wait();m.close();whole.close()
 if rc:raise RuntimeError("render failed")
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--seed",type=int,required=True);p.add_argument("--plan",required=True);p.add_argument("--record",required=True);p.add_argument("--out",required=True)
 a=p.parse_args();render(a.record,a.seed,a.plan,a.out)
if __name__=="__main__":main()

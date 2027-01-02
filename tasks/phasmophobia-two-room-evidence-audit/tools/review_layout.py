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
MODEL_VIEWPORT=(968,250,288,216)
PLAYER_VIEWPORT=(16,12,928,696)
WRIST_VIEWPORT=(968,481,288,216)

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
 panel(whole,PLAYER_VIEWPORT)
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
 txt(968,228,"NATIVE MODEL CAMERA (4:3)",15)
 panel(im,MODEL_VIEWPORT)
 txt(968,466,"NATIVE WRIST CAMERA (4:3)",13)
 panel(wrist,WRIST_VIEWPORT)
 return canvas

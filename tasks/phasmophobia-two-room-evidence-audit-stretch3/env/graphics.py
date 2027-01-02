from functools import lru_cache
from io import BytesIO
import random
from PIL import Image,ImageDraw,ImageFont
def png(im):
 s=BytesIO(); im.save(s,format="PNG",compress_level=3);return s.getvalue()
def cube(im):
 w,h=im.size;a=Image.new("RGB",(3*w,2*h))
 for j in range(6):a.paste(im,(w*(j%3),h*(j//3)))
 return png(a)
def panel(title,sub,c=(20,48,56)):
 im=Image.new("RGB",(160,160),c);d=ImageDraw.Draw(im)
 d.rounded_rectangle((6,6,153,153),radius=8,outline=(193,203,195),width=3)
 d.text((80,57),title,font=ImageFont.load_default(size=19),anchor="mm",fill=(245,247,235))
 d.text((80,96),sub,font=ImageFont.load_default(size=14),anchor="mm",fill=(220,224,206))
 return im
@lru_cache(maxsize=1)
def scene_assets():
 rng=random.Random(832);floor=Image.new("RGB",(256,256),(100,74,49));d=ImageDraw.Draw(floor)
 for j in range(8):
  y=j*32;k=(147+j%3*10,106+j%3*7,71+j%3*5)
  d.rectangle((0,y+1,255,y+30),fill=k)
  for _ in range(100):
   x=rng.randrange(256);p=rng.randrange(y+2,y+30);d.line((x,p,min(255,x+rng.randrange(4,48)),p),fill=tuple(v-9 for v in k))
 book=Image.new("RGB",(160,160),(211,194,148));d=ImageDraw.Draw(book)
 d.rectangle((8,11,75,146),fill=(245,234,203));d.rectangle((82,11,152,146),fill=(245,234,203))
 for y in range(25,141,12):d.line((13,y,69,y),fill=(194,189,171));d.line((86,y,145,y),fill=(194,189,171))
 d.text((80,12),"FIELD JOURNAL",font=ImageFont.load_default(size=11),anchor="mt",fill=(51,47,42))
 written=book.copy();d=ImageDraw.Draw(written)
 for x in (21,91):
  for y in (46,70,94,118):d.line([(x+i*5,y+rng.randrange(-4,5)) for i in range(9)],fill=(72,55,53),width=2)
 # Opaque architectural backdrop: original twilight garden illustration,
 # not a captured game image or an additional navigable outdoor area.
 garden=Image.new("RGB",(256,192))
 dp=ImageDraw.Draw(garden)
 for y in range(192):
  t=y/191;dp.line((0,y,255,y), fill=(int(66-37*t),int(92-45*t),int(115-56*t)))
 g=random.Random(921)
 # Distant hedges and sparse branch silhouettes.
 for k in range(70):
  x=g.randrange(256);r=g.randrange(8,24);cy=g.randrange(104,156)
  dp.ellipse((x-r,cy-r,x+r,cy+r),fill=(17+g.randrange(13),37+g.randrange(14),34+g.randrange(14)))
 dp.rectangle((0,149,255,191),fill=(22,36,37))
 for x in range(0,256,23):
  dp.polygon([(x,186),(x,120),(x+6,111),(x+12,120),(x+12,186)],fill=(53,57,54))
 for y in (139,168):dp.rectangle((0,y,255,y+5),fill=(47,53,49))
 for x,y in ((45,91),(209,97)):
  dp.ellipse((x-3,y-3,x+3,y+3),fill=(184,160,87))
  dp.ellipse((x-1,y-1,x+1,y+1),fill=(228,206,140))
 mats={"journalPanel":panel("GHOST JOURNAL","SELECT ONE",(52,42,35)),"journalShade":panel("SHADE","PRESS",(61,70,76)),"journalMyling":panel("MYLING","PRESS",(64,75,57)),"journalRevenant":panel("REVENANT","PRESS",(85,51,47)),"garden":garden,"roomA":panel("ROOM A","READING ROOM",(60,75,61)),"roomB":panel("ROOM B","GUEST ROOM",(77,54,52)),
       "station":panel("FIELD KIT","INVESTIGATION",(46,48,50)),"thermo":panel("THERMO","C / HOLD",(31,65,77)),
       "emf":panel("EMF METER","1 2 3 4 5",(34,79,54)),"book":book,"written":written,"freezing":panel("-5.2 C","FREEZING",(27,79,101)),"nonfreezing":panel("1.4 C","COLD",(33,76,89)),"emf5":panel("EMF 5","EVENT",(90,45,26)),"emf2":panel("EMF 2","EVENT",(36,80,54))}
 # Original, seeded surface details shared by the native and replay cameras.
 # These are diffuse procedural materials, not scan-derived/PBR assets.
 def surface(kind,base,seed):
  from math import sin,pi
  rr=random.Random(seed);dim=160;im=Image.new("RGB",(dim,dim));px=im.load()
  for y in range(dim):
   for x in range(dim):
    if kind=="wood":
     # Fine grain, subtle colour changes, and occasional long open pores.
     v=4.1*sin(y*.39+1.8*sin(x*.024))+2.2*sin(y*1.77+x*.029)+rr.gauss(0,2)
     if (y+(x//17))%27==1:v-=5
    elif kind=="fabric":
     v=2.5*((x%3==0)+(y%3==0))-2+rr.gauss(0,1.7)
    else:
     v=2.2*sin(x*.05+y*.069)+2.5*sin(y*.137)+rr.gauss(0,2.4)
    px[x,y]=tuple(max(0,min(255,int(b+v))) for b in base)
  return im
 surfaces={
  "plasterA":("plaster",(151,147,132),310,3,.10),
  "plasterB":("plaster",(162,156,146),311,3,.10),
  "cabinet":("wood",(95,64,43),341,16,.22),
  "counterWood":("wood",(138,104,74),343,22,.26),
  "staging":("wood",(63,66,61),344,10,.20),
  "skirtWood":("wood",(89,60,41),346,14,.24),
  "carpetA":("fabric",(78,106,91),360,1,.05),
  "carpetB":("fabric",(112,81,73),361,1,.05),
  "upholstery":("fabric",(126,114,93),362,1,.06),
  "cushion":("fabric",(159,144,111),363,1,.06),
  "linen":("fabric",(211,183,138),364,1,.03)}
 a={"floorwood.png":png(floor)}
 parts=['<texture name="floorwood" type="2d" file="floorwood.png"/><material name="wood" texture="floorwood" texrepeat="7 9" reflectance=".04" shininess=".06" specular=".15"/>']
 for key,(kind,base,seed,shine,spec) in surfaces.items():
  a[key+".png"]=cube(surface(kind,base,seed))
  emiss='.16' if key=='linen' else '0'
  parts.append(f'<texture name="{key}_tex" type="cube" file="{key}.png" gridsize="2 3" gridlayout="RLUDFB"/><material name="{key}" texture="{key}_tex" rgba="1 1 1 1" shininess="{shine/100}" specular="{spec}" emission="{emiss}"/>')
 for key,im in mats.items():
  if im.width!=im.height: im=im.resize((192,192),Image.Resampling.LANCZOS)
  a[key+".png"]=cube(im);parts.append(f'<texture name="{key}_tex" type="cube" file="{key}.png" gridsize="2 3" gridlayout="RLUDFB"/><material name="{key}" texture="{key}_tex" rgba="1 1 1 1"/>')
 return "".join(parts),a

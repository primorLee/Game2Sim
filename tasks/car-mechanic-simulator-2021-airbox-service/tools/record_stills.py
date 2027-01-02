"""Use the simulator's native camera at physical states in an actual trace."""
import argparse,base64,gzip,io,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image
from env.workshop import Workshop
from env.rules import GOALS
from tools.media_timeline import restore,raw_digest

def stills(record,seed,to):
    w=Workshop(seed);goals=set();to.mkdir(parents=True,exist_ok=True)
    meta={"seed":seed,"uncompressed_record_sha256":raw_digest(record),"renderer":"PyBullet TinyRenderer", "files":{}}
    try:
        with gzip.open(record,"rt") as r:
            for line in r:
                s=json.loads(line)
                goals.update(e['event'] for e in s['events'] if e['event'] in GOALS)
                if s['t']==0.0:
                    restore(w,s,goals)
                    for tag,view,W,H in (("shop","shop",1280,720),("airbox","object",896,504)):
                        buf=w.rgb(W,H,view)
                        f=f"panda-{tag}.jpg"
                        Image.frombytes("RGBA",(W,H),buf).convert("RGB").save(to/f,quality=89)
                        meta["files"][f]={"t":s['t'],"view":view}
                for ev,tag in (("hood_opened","hood-open"),("physical_retainer_pulled","retainer-pull")):
                    fn="panda-"+tag+".jpg"
                    if fn not in meta["files"] and any(e["event"]==ev for e in s["events"]):
                        restore(w,s,goals)
                        Image.frombytes("RGBA",(1280,720),w.rgb(1280,720,"work")).convert("RGB").save(to/fn,quality=89)
                        meta["files"][fn]={"t":s["t"],"view":"work","actual_event":ev}
                if "lid" in s['held']:
                    restore(w,s,goals)
                    f="panda-held-lid.jpg"
                    Image.frombytes("RGBA",(1280,720),w.rgb(1280,720,'work')).convert("RGB").save(to/f,quality=89)
                    meta["files"][f]={"t":s['t'],"view":"work","physically_held":s["held"]}
                    f="panda-native-wrist.jpg"
                    (to/f).write_bytes(base64.b64decode(w.observe()['images_jpeg_base64']['wrist']))
                    meta["files"][f]={"t":s['t'],"view":"wrist","public_api_verbatim_jpeg":True}
                    break
        assert len(meta["files"])==6
        (to/"native-stills.json").write_text(json.dumps(meta,indent=2)+"\n")
    finally:w.close()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("record",type=Path);p.add_argument("--seed",type=int,default=81);p.add_argument("--out",type=Path,default=Path("evidence"))
    s=p.parse_args();stills(s.record,s.seed,s.out)

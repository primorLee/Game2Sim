"""Actual native API frames, without any title/HUD, from a physical seed-101 approach."""
import argparse,base64,hashlib,json,io
from PIL import Image
from pathlib import Path
from env.room import Room
from env.layout import HOVER

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);r=Room(101)
    rows=[]
    def take(stage):
        ob=r.observe()
        for key,b64 in ob['images_jpeg_base64'].items():
            data=base64.b64decode(b64);path=out/f'{stage}-{key}.jpg';path.write_bytes(data)
            rows.append({'file':path.name,'simulation_t':r.game.t,'sha256':hashlib.sha256(data).hexdigest()})
    try:
        take('entry')
        # Same native renderer/immutable scene, comparable oblique player-style
        # reference viewpoint. This is an extra evidence camera, not model input.
        f=io.BytesIO()
        Image.frombytes('RGBA',(960,540),r.rgb(960,540,'shop')).convert('RGB').save(f,'JPEG',quality=92)
        data=f.getvalue();(out/'source-room-shop.jpg').write_bytes(data)
        rows.append({'file':'source-room-shop.jpg','simulation_t':r.game.t,'sha256':hashlib.sha256(data).hexdigest(),'camera':'native shop view'})
        if hasattr(r,'dock'):r.dock()
        x,y,z=r.pos(r.trash[0])
        r.move(x,y,HOVER);r.move(x,y,z+.065)
        take('pregrasp')
        assert not r.scratch()[1]
        # Physically reach the actual paint rack without grasping, render its
        # real native wrist image for the source roller-tool viewpoint.
        r.move(x,y,HOVER)
        tx,ty,tz=r.pos(r.tools[r.game.request]);r.move(tx,ty-.012,HOVER);r.move(tx,ty+.043,tz+.095)
        ob=r.observe();data=base64.b64decode(ob['images_jpeg_base64']['wrist'])
        (out/'source-applicator-wrist.jpg').write_bytes(data)
        rows.append({'file':'source-applicator-wrist.jpg','simulation_t':r.game.t,'sha256':hashlib.sha256(data).hexdigest(),'camera':'native actual wrist view'})
        assert not r.scratch()[1]
    finally:r.close()
    (out/'native-unlabeled-shots.json').write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out');a=p.parse_args();main(a.out)

"""Capture actual unannotated native camera screenshots from a single trial."""
import argparse,base64,io,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image
from env.factory import Factory
from env.layout import HOVER
from policies.plans import configure,find
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("output",type=Path);a=ap.parse_args()
    a.output.mkdir(exist_ok=True,parents=True);s=Factory(41)
    def snap(name,view,w=1280,h=720):
        Image.frombytes("RGBA",(w,h),s.rgb(w,h,view)).convert("RGB").save(a.output/name)
    def custom(name,eye,target,fov):
        w,h=1280,720
        rgba=s.render_rgb(w,h,eye,target,fov,up=(0,0,1))
        Image.frombytes("RGBA",(w,h),rgba).convert("RGB").save(a.output/name)
    try:
        custom("whole-scene.png",(1.59,-1.61,1.42),(-.06,.02,.33),47)
        custom("scene-lighting.png",(1.62,-1.84,1.58),(-.25,.05,.68),57)
        snap("overview.png","overview")
        configure(s)
        b=find(s,"ore","ore3",False);x,y,z=s.pos(b)
        s.move(x,y,HOVER);s.move(x,y,z);s.grip(True);s.move(x,y,HOVER)
        assert b in s._contacts()[1], "capture must actually hold ore"
        custom("robot-working.png",(1.17,-1.36,1.42),(.28,0,.14),46)
        custom("objects-closeup.png",(x+.31,y-.29,.39),(x,y,.15),45)
        frame=s.observe()
        # Lossless PNG encoding of pixels decoded from the exact API JPEGs.
        for view,name in (("wrist","robot-camera.png"),("overview","model-overview.png")):
            Image.open(io.BytesIO(base64.b64decode(frame["images_jpeg_base64"][view]))).save(a.output/name)
    finally:s.close()
if __name__=="__main__":main()

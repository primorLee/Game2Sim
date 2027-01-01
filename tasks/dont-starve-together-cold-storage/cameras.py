"""RTX observing stage, linked to measured PhysX poses. No scripted motion."""
from pathlib import Path
import numpy as np
from pxr import Gf, UsdGeom as G
import omni.usd
import omni.replicator.core as rep

ASSETS=Path(__file__).resolve().parent/'assets'
CAMERAS={
    'overview':((1.20,-1.08,.99),(.327,-.007,.235),45.),
    'mast':((.536,-.694,.713),(.451,-.051,.038),39.),
    'detail':((.861,-.515,.439),(.451,-.086,.064),38.),
    'player':((.878,-.807,1.006),(.437,-.081,.040),34.),
    'top':((.45,-.06,.86),(.45,-.04,0.),40.),
    'wrist':((.072,0,.040),(0.,0.,.121),70.),
}


def matrix(p):
    m=Gf.Matrix4d(1.)
    m.SetRotate(Gf.Quatd(float(p[6]),*map(float,p[3:6])))
    m.SetTranslateOnly(Gf.Vec3d(*map(float,p[:3])))
    return m


def view(eye,at,up):
    return Gf.Matrix4d(1.).SetLookAt(Gf.Vec3d(*eye),Gf.Vec3d(*at),Gf.Vec3d(*up)).GetInverse()


class Cameras:
    def __init__(self,app,names):
        self.app=app
        ctx=omni.usd.get_context()
        ctx.new_stage()
        s=ctx.get_stage()
        s.GetRootLayer().subLayerPaths=[str(ASSETS/(n+'.usdc')) for n in ['room','arm','wrist']]
        G.SetStageUpAxis(s,'Z')
        G.SetStageMetersPerUnit(s,1.)
        root=G.Xform.Define(s,'/Props')
        root.GetPrim().GetReferences().AddReference(str(ASSETS/'station.usdc'),'/Station')
        self.arm={}
        for b in s.GetPrimAtPath('/World/Bodies').GetChildren():
            name=b.GetName().split('_',1)[1]
            if name!='world':
                self.arm[name]=G.Xformable(b).MakeMatrixXform()
        self.items={p.GetName():G.Xformable(p).MakeMatrixXform() for p in root.GetPrim().GetChildren()
                    if p.GetName() in ('berries','carrot','pumpkin','monster','meat','button')}
        assert len(self.arm)==11 and len(self.items)==6
        self.transforms={}
        self.products={}
        self.images={}
        for name,(width,height) in names.items():
            eye,at,angle=CAMERAS[name]
            cam=G.Camera.Define(s,'/Cameras/'+name)
            cam.CreateVerticalApertureAttr(24.)
            cam.CreateHorizontalApertureAttr(24.*width/height)
            cam.CreateFocalLengthAttr(12./np.tan(np.deg2rad(angle)/2))
            cam.CreateClippingRangeAttr(Gf.Vec2f(.003,40.))
            self.transforms[name]=cam.AddTransformOp()
            if name=='wrist':
                self.rel=view(eye,at,(-1.,0.,0.))
            else:
                self.transforms[name].Set(view(eye,at,(0.,0.,1.)))
        for _ in range(12):app.update()
        app.reset_render_settings()
        for name,shape in names.items():
            product=rep.create.render_product('/Cameras/'+name,shape)
            rgb=rep.AnnotatorRegistry.get_annotator('rgb')
            rgb.attach([product])
            self.products[name]=product
            self.images[name]=rgb
        self.dim=names
        self.first=True

    def draw(self,links,link_names,food,food_names,stroke,samples=3):
        from pxr import Sdf
        with Sdf.ChangeBlock():
            for n,p in zip(link_names,links):
                t=matrix(p)
                self.arm[str(n)].Set(t)
                if n=='hand' and 'wrist' in self.transforms:
                    self.transforms['wrist'].Set(self.rel*t)
            for n,p in zip(food_names,food):
                self.items[str(n)].Set(matrix(p))
            self.items['button'].Set(matrix((.624,.052,.051-float(stroke),0.,0.,0.,1.)))
        for _ in range(10 if self.first else 1):
            self.app.update()
        self.first=False
        rep.orchestrator.step(rt_subframes=samples,delta_time=0.,pause_timeline=False)
        out={}
        for name,annot in self.images.items():
            w,h=self.dim[name]
            pixel=np.asarray(annot.get_data())
            if pixel.size not in (w*h*4,w*h*3) or pixel.dtype!=np.uint8:
                raise RuntimeError('Invalid RGB readback for '+name)
            out[name]=pixel.reshape(h,w,-1)[:,:,:3].copy()
        return out

    def close(self):
        # In Kit 106.5 multiple RGB products share a HostCopy node. Let the
        # stage own graph teardown so that no product removes it twice.
        rep.orchestrator.stop()
        rep.orchestrator.wait_until_complete()
        ctx=omni.usd.get_context()
        if ctx.can_close_stage():
            ctx.close_stage()
        self.app.update()

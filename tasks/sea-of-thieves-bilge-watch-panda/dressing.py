from pxr import UsdGeom as G
from pathlib import Path


def carrier(s):
    """The free chassis and four independently measured wheel assemblies."""
    from pxr import Sdf

    src = Sdf.Layer.FindOrOpen(str(Path(__file__).resolve().parent / "assets/carrier.usdc"))

    def make(obj, name):
        path = "/Vehicle/" + name
        if not Sdf.CopySpec(src, Sdf.Path("/Carrier/" + obj), s.GetRootLayer(), Sdf.Path(path)):
            raise RuntimeError("missing carrier component: " + obj)
        return G.Xform.Get(s, path).MakeMatrixXform()

    G.Imageable(s.GetPrimAtPath("/Carrier")).MakeInvisible()
    G.Xform.Define(s, "/Vehicle")
    return {
        "chassis": make("chassis", "chassis"),
        **{"wheel" + str(i): make("tire", "wheel" + str(i)) for i in range(4)},
    }

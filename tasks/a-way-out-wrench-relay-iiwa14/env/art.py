"""Rendering utilities. All additions are rigid visual children with zero mass."""

import struct
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

from env.arm import vec

TEXTURES = Path(__file__).with_name("textures")


def color(rgb):
    return tuple(x / 255 for x in bytes.fromhex(rgb)) if isinstance(rgb, str) else rgb


class Art:
    def __init__(self, root):
        self.root = root
        self.w = root.find("worldbody")
        self.a = root.find("asset")
        self.files = {}
        ET.SubElement(root, "statistic", center="0 -1.5 .1", extent="1.65")
        vis = ET.SubElement(root, "visual")
        ET.SubElement(vis, "global", offwidth="1600", offheight="900", fovy="42")
        ET.SubElement(
            vis,
            "quality",
            offsamples="4",
            shadowsize="4096",
            numslices="32",
            numstacks="16",
        )
        ET.SubElement(
            vis, "map", znear=".007", zfar="50", shadowscale="1", shadowclip="2.24"
        )
        ET.SubElement(vis, "headlight", active="0")
        self.vis = vis

    def mat(self, name, rgb, spec=0.12, shine=0.25, **opts):
        ET.SubElement(
            self.a,
            "material",
            name=name,
            rgba=vec((*color(rgb), 1)),
            specular=str(spec),
            shininess=str(shine),
            **opts,
        )
        return name

    def texture(self, filename, repeat=(1, 1), sky=False):
        # Decode the original JPEG to MuJoCo's in-memory RGB texture format.
        image = Image.open(TEXTURES / (filename + ".jpg")).convert("RGB")
        file = filename + ".rgb"
        self.files[file] = struct.pack("ii", *image.size) + image.tobytes()
        attrs = (
            dict(type="skybox", gridsize="2 3", gridlayout="RLUDFB")
            if sky
            else dict(type="2d")
        )
        ET.SubElement(self.a, "texture", name=filename, file=file, **attrs)
        if not sky:
            self.mat(
                filename,
                "ffffff",
                0.06,
                0.15,
                texture=filename,
                texuniform="true",
                texrepeat=vec(repeat),
            )
        return filename

    def geom(self, typ, p, sz, c, parent=None, *, alpha=1.0, **opts):
        props = dict(
            type=typ, size=vec(sz), contype="0", conaffinity="0", mass="0", group="2"
        )
        if p is not None:
            props.update(pos=vec(p))
        if (
            isinstance(c, str)
            and len(c) == 6
            and all(s in "0123456789abcdefABCDEF" for s in c)
        ):
            props["rgba"] = vec((*color(c), alpha))
        else:
            props["material"] = c
        return ET.SubElement(
            self.w if parent is None else parent, "geom", **props, **opts
        )

    def block(self, p, size, c, parent=None, **kw):
        return self.geom("box", p, size, c, parent, **kw)

    def cyl(self, p, r, h, c, parent=None, **kw):
        return self.geom("cylinder", p, (r, h), c, parent, **kw)

    def oval(self, p, size, c, parent=None, **kw):
        return self.geom("ellipsoid", p, size, c, parent, **kw)

    def line(self, a, b, r, c, parent=None, **kw):
        return self.geom("capsule", None, (r,), c, parent, fromto=vec((*a, *b)), **kw)

    def cable(self, points, r, c):
        for a, b in zip(points, points[1:]):
            self.line(a, b, r, c)

    def ring(self, p, r, t, c, parent=None, n=24):
        pts = [
            (p[0] + r * np.cos(a), p[1] + r * np.sin(a), p[2])
            for a in np.linspace(0, 2 * np.pi, n + 1)
        ]
        for x, y in zip(pts, pts[1:]):
            self.line(x, y, t, c, parent)

    def camera(self, name, eye, target, fov, up=(0, 0, 1)):
        back = np.subtract(eye, target)
        back = back / np.linalg.norm(back)
        x = np.cross(up, back)
        x = x / np.linalg.norm(x)
        ET.SubElement(
            self.w,
            "camera",
            name=name,
            pos=vec(eye),
            xyaxes=vec((*x, *np.cross(back, x))),
            fovy=str(fov),
        )

    def light(
        self,
        name,
        eye,
        aim,
        rgb,
        ambient=(0.0, 0.0, 0.0),
        shadow=False,
        sun=False,
        **opts,
    ):
        ET.SubElement(
            self.w,
            "light",
            name=name,
            pos=vec(eye),
            dir=vec(np.subtract(aim, eye)),
            diffuse=vec(rgb),
            ambient=vec(ambient),
            specular=vec(np.array(rgb) * 0.55),
            castshadow=str(shadow).lower(),
            directional=str(sun).lower(),
            **opts,
        )

    def hide(self, name):
        self.w.find(f'.//geom[@name="{name}"]').set("rgba", "0 0 0 0")

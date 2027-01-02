"""What is only seen of the robot, drawn over its plain shapes. The yard around it is in env/real.py.

Nothing here has mass or contact, so a trial gives the same numbers with and without it. Everything is made by this code.
"""

import math
import re

ONLY_SEEN = 'contype="0" conaffinity="0" group="2" mass="0"'
PAINTS = (("lens", ".02 .025 .05 1", 'roughness=".05" metallic="0"'),
          ("shell", ".52 .52 .505 1", 'roughness=".45" metallic="0"'),
          ("carbon", ".13 .14 .16 1", 'roughness=".55" metallic="0"'),
          ("steel", ".36 .365 .37 1", 'roughness=".5" metallic=".25"'),
          ("steel_head", ".30 .30 .32 1", 'roughness=".42" metallic=".8"'),
          ("twine", ".62 .52 .34 1", 'roughness=".9"'),
          ("grey", ".30 .30 .30 1", 'roughness=".5" metallic="0"'),
          ("midgrey", ".18 .18 .18 1", 'roughness=".55" metallic="0"'),
          ("pale", ".36 .38 .44 1", 'roughness=".4" metallic="0"'),
          ("dark", ".05 .05 .055 1", 'roughness=".6" metallic="0"'),
          ("signal", ".25 .75 1 1", 'emission=".7"'),
          ("lamp", "1 .95 .75 1", 'emission=".8"'))
WHITE, DARK, STEEL, SIGNAL = ("material='shell'", "material='carbon'", "material='steel'", "material='signal'")

OMRON = ("steel", "carbon", "grey", "midgrey", "grey", "shell", "pale", "dark")  # the paint of each of its meshes, close to omron_mobile_base.xml


def assets():
    return "".join(f'<mesh name="omron_{k}" file="omron_{k}.msh" inertia="shell"/>' for k in range(len(OMRON))) + "".join(f'<material name="{name}" rgba="{rgba}" {more}/>' for name, rgba, more in PAINTS)


def geom(kind, size, pos, paint, extra=""):
    nums = lambda v: " ".join(f"{float(n):.4f}" for n in v)
    paint = paint if "=" in paint else f'rgba="{paint}"'
    return f'<geom type="{kind}" size="{nums(size)}" pos="{nums(pos)}" {paint} {ONLY_SEEN} {extra}/>'


def rod(a, b, radius, paint, kind="capsule"):
    ends = " ".join(f"{float(n):.4f}" for n in (*a, *b))
    paint = paint if "=" in paint else f'rgba="{paint}"'
    return f'<geom type="{kind}" size="{radius}" fromto="{ends}" {paint} {ONLY_SEEN}/>'


def twin(shapes, paint=STEEL):
    """The same shapes once more, only seen: the plain ones are not drawn where the look is."""
    out = []
    for g in re.findall(r"<geom [^>]*/>", shapes):
        g = re.sub(r' (name|mass|rgba)="[^"]*"', "", g)
        out.append(g.replace("/>", f" {paint} {ONLY_SEEN}/>"))
    return "".join(out)


def robot(holder, mast):
    """The LD-60 from its own meshes with the column of the PandaOmron, steel under the holder of the hammer, and behind the rack a mast with a camera."""
    out = [f'<geom type="mesh" mesh="omron_{k}" material="{paint}" pos="0 0 .192" {ONLY_SEEN}/>' for k, paint in enumerate(OMRON)]
    out += [geom("cylinder", (.12, .152), (.15, 0, .535), WHITE), geom("cylinder", (.1125, .008), (.15, 0, .692), WHITE), geom("cylinder", (.123, .006), (.15, 0, .39), DARK), geom("cylinder", (.123, .005), (.15, 0, .68), DARK)]
    hx, hy, hz = holder
    out += [rod((hx - .2, -.245, .33), (hx - .2, hy, hz - .03), .009, STEEL), rod((hx + .05, -.245, .33), (hx + .05, hy, hz - .033), .009, STEEL)]
    for x in (hx - .2, hx + .05):
        out.append(geom("box", (.02, .004, .03), (x, -.252, .33), DARK))
    x, y, z = mast
    top, pitch = z - .05, 'euler="0 .55 0"'
    tilt = lambda a, b, c: (x + .02 + a * math.cos(.55) + c * math.sin(.55), y + b, z - a * math.sin(.55) + c * math.cos(.55))
    out += [rod((x, y, .38), (x, y, top), .016, DARK, "cylinder"), geom("cylinder", (.034, .006), (x, y, .389), DARK), geom("cylinder", (.026, .022), (x, y, .41), DARK), geom("cylinder", (.021, .012), (x, y, 1.02), STEEL)]
    out += [geom("cylinder", (.02, .014), (x, y, top), DARK), rod((x, y, top), (x + .015, y, z - .01), .010, STEEL)]
    out += [geom("box", (.028, .06, .022), tilt(0, 0, 0), DARK, pitch), geom("box", (.030, .050, .016), tilt(0, 0, 0), WHITE, pitch), geom("box", (.002, .056, .018), tilt(.0295, 0, 0), ".03 .03 .035 1", pitch)]
    for b in (-.035, 0, .035):  # two lenses, and a lamp between them
        out.append(geom("cylinder", (.011 if b else .005, .0025), tilt(.032, b, 0), "material='lens'" if b else SIGNAL, 'euler="0 2.1208 0"'))
    cable = [(x - .015, y + .02, z - .03), (x - .045, y + .025, z - .10), (x - .022, y + .012, z - .24)] + [(x - .021 - .003 * (k % 2), y + .006, h) for k, h in enumerate((1.25, 1.02, .80, .60))] + [(x - .015, y + .02, .41)]
    out += [rod(a, b, .0035, ".04 .04 .045 1") for a, b in zip(cable, cable[1:])]
    for h in (.60, .90, 1.2, 1.45):  # straps that hold the cable
        out.append(geom("cylinder", (.019, .004), (x, y, h), ".05 .05 .055 1"))
    return "".join(out)

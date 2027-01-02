"""What is only seen of the robot and the pump, drawn over the plain shapes of env/world.py. The farm around them is in env/real.py.

Nothing here has mass or contact, and the water does not see it, so a trial gives the same numbers with and
without it. Everything is made by this code.
"""

import math

ONLY_SEEN = 'contype="0" conaffinity="0" group="2" mass="0"'
PAINTS = (("lens", ".02 .025 .05 1", 'roughness=".05" metallic="0"'),
          ("redpaint", ".50 .07 .05 1", 'roughness=".42" metallic="0"'),
          ("shell", ".52 .52 .505 1", 'roughness=".45" metallic="0"'),
          ("carbon", ".13 .14 .16 1", 'roughness=".55" metallic="0"'),
          ("steel", ".36 .365 .37 1", 'roughness=".5" metallic=".25"'),
          ("glow", ".25 .75 1 1", 'emission=".7"'),
          ("lamp", "1 .95 .75 1", 'emission=".8"'))


def assets():
    return "".join(f'<material name="{name}" rgba="{rgba}" {more}/>' for name, rgba, more in PAINTS)


def geom(kind, size, pos, paint, extra=""):
    nums = lambda v: " ".join(f"{float(n):.4f}" for n in v)
    paint = paint if "=" in paint else f'rgba="{paint}"'
    return f'<geom type="{kind}" size="{nums(size)}" pos="{nums(pos)}" {paint} {ONLY_SEEN} {extra}/>'


def rod(a, b, radius, paint, kind="capsule"):
    ends = " ".join(f"{float(n):.4f}" for n in (*a, *b))
    paint = paint if "=" in paint else f'rgba="{paint}"'
    return f'<geom type="{kind}" size="{radius}" fromto="{ends}" {paint} {ONLY_SEEN}/>'


WHITE, DARK, STEEL, GLOW = ("material='shell'", "material='carbon'", "material='steel'", "material='glow'")


def button():
    """The head of the pump, which can be pushed down."""
    return geom("cylinder", (.044, .007), (0, 0, .002), "material='redpaint'") + geom("ellipsoid", (.044, .044, .006), (0, 0, .0085), "material='redpaint'") + geom("cylinder", (.026, .012), (0, 0, -.012), STEEL)


def robot(holder, mast):
    """The round base with a column for the arm, and at its side a ring that holds the watering can, and behind it a mast with a camera. `holder` is the middle of the ring."""
    out = [geom("cylinder", (.212, .021), (0, 0, .03), DARK), geom("cylinder", (.25, .048), (0, 0, .105), WHITE), geom("cylinder", (.2505, .004), (0, 0, .158), DARK),
           geom("cylinder", (.25, .018), (0, 0, .182), WHITE), geom("ellipsoid", (.25, .25, .022), (0, 0, .2), WHITE), geom("cylinder", (.19, .002), (0, 0, .219), DARK)]
    for k in range(12):  # screws on the deck
        a = 2 * math.pi * (k + .5) / 12
        out.append(geom("cylinder", (.006, .003), (.178 * math.cos(a), .178 * math.sin(a), .221), STEEL))
    out += [geom("box", (.004, .05, .018), (-.247, 0, .11), DARK), geom("box", (.003, .012, .006), (-.250, .02, .11), GLOW),
            geom("cylinder", (.022, .006), (-.12, .12, .225), ".95 .8 .15 1"), geom("cylinder", (.015, .012), (-.12, .12, .24), ".85 .12 .1 1")]
    for s in (-1, 1):  # lamps
        out.append(geom("cylinder", (.014, .004), (.244, s * .055, .12), "material='lamp'", 'euler="0 1.5708 0"'))
    out += [geom("box", (.075, .06, .014), (-.13, 0, .234), DARK), geom("box", (.05, .04, .008), (-.13, 0, .254), STEEL)]  # the computer of the arm
    out += [geom("cylinder", (.083, .058), (.09, 0, .278), WHITE), geom("cylinder", (.086, .006), (.09, 0, .232), DARK), geom("cylinder", (.086, .005), (.09, 0, .335), DARK)]
    x, y, z = holder
    out.append(geom("cylinder", (.117, .004), (x, y, z - .004), STEEL))
    for k in range(32):  # the rim, 2 mm of sheet steel
        a = 2 * math.pi * k / 32
        out.append(geom("box", (.0012, .0118, .016), (x + .118 * math.cos(a), y + .118 * math.sin(a), z + .004), STEEL, f'euler="0 0 {a}"'))
    for s in (-1, 1):
        out.append(rod((.02 + s * .05, -.17, .2), (x + s * .05, y + .04, z - .012), .009, STEEL))
    x, y, z = mast
    top, pitch = z - .05, 'euler="0 .6 0"'
    tilt = lambda a, b, c: (x + .03 + a * math.cos(.6) + c * math.sin(.6), y + b, z - a * math.sin(.6) + c * math.cos(.6))
    out += [rod((x, y, .22), (x, y, top), .016, DARK, "cylinder"), geom("box", (.04, .035, .004), (x, y, .225), STEEL), geom("cylinder", (.026, .022), (x, y, .245), DARK), geom("cylinder", (.021, .012), (x, y, .86), STEEL)]
    for a, b in ((-.03, -.025), (.03, -.025), (-.03, .025), (.03, .025)):  # bolts of the foot
        out.append(geom("cylinder", (.005, .004), (x + a, y + b, .231), DARK))
    out += [geom("cylinder", (.02, .014), (x, y, top), DARK), rod((x, y, top), (x + .02, y, z - .01), .010, STEEL)]
    out += [geom("box", (.024, .072, .022), tilt(0, 0, 0), DARK, pitch), geom("box", (.026, .060, .016), tilt(0, 0, 0), WHITE, pitch), geom("box", (.002, .068, .018), tilt(.0255, 0, 0), ".03 .03 .035 1", pitch)]
    for b in (-.045, 0, .045):  # two lenses, and a lamp between them
        out.append(geom("cylinder", (.011 if b else .005, .0025), tilt(.028, b, 0), "material='lens'" if b else GLOW, 'euler="0 2.1708 0"'))
    cable = [(x - .015, y + .02, z - .03), (x - .05, y + .03, z - .10), (x - .022, y + .012, z - .24)] + [(x - .021 - .003 * (k % 2), y + .006, h) for k, h in enumerate((1.05, .87, .66, .46))] + [(x - .03, y + .03, .30), (x + .0, y + .065, .245)]
    out += [rod(a, b, .0035, ".04 .04 .045 1") for a, b in zip(cable, cable[1:])]
    for h in (.42, .70, 1.0, 1.25):  # straps that hold the cable
        out.append(geom("cylinder", (.019, .004), (x, y, h), ".05 .05 .055 1"))
    return "".join(out)


def clock(share):
    minutes = 360 + int(share * 1200) // 10 * 10
    hour = minutes // 60 % 24
    return f"{(hour - 1) % 12 + 1}:{minutes % 60:02d} {'am' if hour < 12 else 'pm'}"

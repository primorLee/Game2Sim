"""A secured steel tray with three loose, compliant pieces of fruit.

Each banana has five curved segments. The cut ends flex out of plane and
the two shoulders bend in the plane of the curve. A split, sprung middle
section also yields under a pinch. No motion is prescribed during play.
"""

from functools import lru_cache
from math import cos, pi, sin, tau


def _v(values):
    return " ".join(f"{x:.8g}" for x in values)


def _part(name, length, curve, radius, lo, hi, anchor, half):
    """Build a closed curved peel segment. Its convex hull is the contact."""
    vertices = []
    normals = []
    faces = []
    count = 6
    sides = 16
    ring = sides if half == 0 else sides // 2 + 1
    for i in range(count + 1):
        t = lo + (hi - lo) * i / count
        x = length * (t - 0.5) - anchor
        y = -curve * (2 * t - 1) ** 2
        base = radius * (0.26 + 0.74 * min(1.0, (max(0.0, sin(t * pi)) * 2.0) ** 0.64)) * (1 - 0.12 * t)
        for j in range(ring):
            a = tau * j / sides + (pi if half < 0 else 0)
            r = base * (1 + 0.034 * cos(5 * a + 0.8 * t))
            # A slight longitudinal variation keeps the peel from resting
            # on a perfectly straight generator along its entire length.
            z = -0.0015 * cos(7.45 * pi * (t - 0.5))
            vertices.extend((x, y + r * cos(a), z + r * sin(a)))
            normals.extend((4 * curve * (2 * t - 1) / length * cos(a), cos(a), sin(a)))
            if i:
                p = (i - 1) * ring + j
                q = (i - 1) * ring + (j + 1) % ring
                faces.extend((p, q, q + ring, p, q + ring, p + ring))
    for j in range(1, ring - 1):
        k = count * ring
        faces.extend((0, j + 1, j, k, k + j, k + j + 1))
    return (
        f'<mesh name="{name}" inertia="shell" vertex="{_v(vertices)}" '
        f'normal="{_v(normals)}" face="{" ".join(map(str, faces))}"/>'
    )


def _banana(n, length, curve, radius, mass, y, hue):
    # A unique bit excludes only contact of this fruit with its own
    # overlapping seam allowances. Robot, tray and other fruit still collide.
    bit = 1 << (n + 13)
    settings = (
        f'contype="{bit}" conaffinity="{(1 << 16) - 1 - bit}" '
        'group="2" friction=".76 .0025 .0004" condim="4" '
        'solref=".009 1" solimp=".92 .99 .0015"'
    )
    key = f"fruit_{n}"
    assets = []
    world = [
        f'<body name="{key}_2" pos="-.558 {y} {0.011 + radius + 0.0014}">',
        f'<freejoint name="{key}_free"/>',
    ]
    core = mass * 0.14
    iy = core * (length**2 * 0.04 + radius**2 * 3) / 12
    world.append(
        f'<inertial mass="{core}" pos="0 0 0" diaginertia="{_v((core * radius**2 * 0.5, iy, iy))}"/>'
    )

    def segment(i, anchor, fraction, half=0):
        name = f"{key}_{i}" if not half else f"{key}_{'top' if half > 0 else 'bottom'}"
        # A fraction of a millimeter overlap at each seam.
        lo = max(0.0, i * 0.2 - 0.0015)
        hi = min(1.0, (i + 1) * 0.2 + 0.0015)
        assets.append(_part(name, length, curve, radius, lo, hi, anchor, half))
        world.append(
            f'<geom type="mesh" name="{name}_peel" mesh="{name}" '
            f'rgba="{hue} 1" mass="{mass * fraction:.8g}" {settings}/>'
        )

    for sign, side in ((1, "top"), (-1, "bottom")):
        world.append(
            f'<body name="{key}_{side}">'
            f'<joint name="{key}_{side}_compress" type="slide" axis="0 0 {-sign}" '
            'range="0 .003" stiffness="1400" damping="5" solreflimit=".008 1"/>'
        )
        segment(2, 0.0, 0.07, sign)
        world.append("</body>")

    for sign in (-1, 1):
        for i in (2 + sign, 2 + 2 * sign):
            outer = i in (0, 4)
            offset = length * sign * (0.20 if outer else 0.10)
            anchor = length * sign * (0.30 if outer else 0.10)
            axis = "0 1 0" if outer else "0 0 1"
            world.append(
                f'<body name="{key}_{i}" pos="{offset} 0 0">'
                f'<joint name="{key}_{i}_bend" type="hinge" axis="{axis}" '
                'range="-.18 .18" damping=".013" stiffness="1.25" armature=".000012"/>'
            )
            segment(i, anchor, 0.126 if outer else 0.214)
        if sign > 0:
            tip = (length * 0.25, -curve - 0.010, 0.0)
            origin = (length * 0.19, -curve + 0.0025, 0.0)
            world.append(
                f'<geom name="{key}_stalk" type="capsule" fromto="{_v(origin + tip)}" '
                f'size=".0059" rgba=".55 .47 .097 1" mass="{mass * 0.026}" {settings}/>'
            )
            world.append(
                f'<geom name="{key}_tip" type="sphere" pos="{_v(tip)}" '
                f'size=".006" rgba=".25 .148 .075 1" mass="{mass * 0.006}" {settings}/>'
            )
        else:
            world.append(
                f'<geom name="{key}_bud" type="sphere" pos="{-length * 0.2} {-curve} 0" '
                f'size=".0065" rgba=".28 .154 .07 1" mass="{mass * 0.008}" {settings}/>'
            )
        world.append("</body></body>")
    world.append("</body>")
    return "".join(assets), "".join(world)


@lru_cache(maxsize=1)
def tray():
    """Return MJCF assets and world bodies. Dimensions in metres, masses in kg."""
    assets = []
    world = ['<body name="steel_tray" pos="-.558 -.335 0">']

    def add(label, x, y, z, w, h, d, mat):
        world.append(
            f'<geom name="tray_{label}" type="box" pos="{x} {y} {z}" '
            f'size="{w} {h} {d}" material="van_{mat}" group="2" '
            'contype="1" conaffinity="1" friction=".72 .003 .0004"/>'
        )

    add("base", 0, 0, 0.004, 0.157, 0.099, 0.004, "steel")
    add("inlay", 0, 0, 0.0095, 0.154, 0.096, 0.0015, "light")
    for k in (-1, 1):
        side = "near" if k < 0 else "far"
        add("end_" + side, k * 0.153, 0, 0.022, 0.004, 0.1, 0.015, "steel")
        add("edge_" + side, 0, k * 0.097, 0.022, 0.151, 0.003, 0.015, "steel")
        add("rim_" + side, 0, k * 0.097, 0.037, 0.156, 0.004, 0.002, "nickel")
    world.append("</body>")

    for n, spec in enumerate(
        (
            (0.222, 0.040, 0.023, 0.146, -0.363, "1 .682 .041"),
            (0.205, 0.041, 0.024, 0.130, -0.314, ".96 .54 .021"),
            (0.198, 0.038, 0.022, 0.115, -0.266, "1 .773 .075"),
        )
    ):
        a, w = _banana(n, *spec)
        assets.append(a)
        world.append(w)
    return "".join(assets), "".join(world)

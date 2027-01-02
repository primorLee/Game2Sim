"""Van bodywork, storage, equipment and physical furnishings.

All room primitives are both visual and contact shapes, except for the solid
worktop's printed skin and scale markings. The worktop contact box is in
scene.py, flush with the z=0 surface. Lengths are metres, masses kg. Cabinets
and bench parts are bolted down, moving hardware is passive.
"""

from contextlib import contextmanager
from pathlib import Path
from xml.sax.saxutils import quoteattr

from .drapes import panel as drape_panel
from .drapes import panel_asset

DECOR = Path(__file__).resolve().parent / "decor"


def _v(nums):
    return " ".join(f"{x:.6g}" for x in nums)


def parts(mixed=False):
    """Return MJCF asset and worldbody fragments."""
    assets = []
    world = []
    sky = quoteattr(str(DECOR / "montorfano.png"))
    assets.append(f'<texture name="van_sky" type="skybox" file={sky} gridsize="2 3" gridlayout="RLUDFB"/>')
    for key in ("felt", "ash", "ruler", "pegboard", "enamel", "service", "plate", "blind"):
        ref = quoteattr(str(DECOR / f"{key}.png"))
        assets.append(f'<texture name="van_{key}" type="2d" file={ref}/>')

    def material(key, rgb, tex="", spec=0.19, shine=0.46, glow=0.0, scale=(1, 1)):
        mapping = f' texture="van_{tex}" texrepeat="{_v(scale)}"' if tex else ""
        color = _v([int(rgb[i : i + 2], 16) / 255 for i in (0, 2, 4)])
        assets.append(
            f'<material name="van_{key}" rgba="{color} 1" specular="{spec}" shininess="{shine}" emission="{glow}"{mapping}/>'
        )

    # The fine green grid artwork is printed on a rigid laminate worktop.
    material("laminate", "ffffff", "felt", 0.13)
    material("oxide", "303136", "enamel", 0.22)
    material("blind", "ffffff", "blind", 0.055)
    assets.append(panel_asset())
    material("rail", "f0e4ce", "ash", 0.24)
    material("wood", "ad8c72", "ash", 0.24)
    material("ruler", "ffffff", "ruler", 0.27)
    material("steel", "a2a5a2", "enamel", 0.63)
    material("shadow", "191f26", spec=0.09)
    material("rubber", "303136", "enamel", 0.15)
    material("blue", "244054", "enamel", 0.34)
    material("sage", "8caeac", "enamel", 0.35)
    material("light", "fff4dc", "enamel", 0.31)
    material("brass", "c69b56", spec=0.61, shine=0.24)
    material("nickel", "b9bdbe", spec=0.55, shine=0.24)
    material("weather", "506275", "enamel", 0.21)
    material("red", "c8482f", "enamel", 0.21)
    material("russet", "914234", "enamel", 0.05)
    material("yellow", "ffad3a", "enamel", 0.21)
    material("aqua", "37a3a7", "enamel", 0.28)
    material("warm", "ffe0aa", glow=0.91, spec=0.02)
    material("glass", "b7e5ee", glow=0.47, spec=0.23)
    material("plate", "ffffff", "plate", scale=(8, 10))
    material("service", "ffffff", "service")
    material("board", "ffffff", "pegboard", spec=0.12)

    section = "shell"

    @contextmanager
    def moving(name, origin, joint):
        # Geometries inside a moving assembly use local coordinates. Set
        # masses explicitly so trim never dominates the moving inertia.
        world.append(f'<body name="{name}" pos="{_v(origin)}"><joint name="{name}" {joint}/>')
        yield
        world.append("</body>")

    def geom(kind, size, mat, pos=None, orientation="", ends=None, *, mass=0, skin=False):
        pose = f'fromto="{_v(ends)}"' if ends else f'pos="{_v(pos)}"'
        contact = 'contype="0" conaffinity="0"' if skin else 'contype="1" conaffinity="1"'
        name = f"van_{section}_{len(world)}"
        world.append(
            f'<geom name="{name}" type="{kind}" {pose} size="{_v(size)}" material="van_{mat}" '
            f'group="2" {contact} mass="{mass:.6g}" {orientation}/>'
        )

    def box(x, y, z, dx, dy, dz, mat, orient="", *, mass=0, skin=False):
        geom("box", (dx * 0.5, dy * 0.5, dz * 0.5), mat, (x, y, z), orient, mass=mass, skin=skin)

    def tube(a, b, radius, mat, rounded=False, *, mass=0):
        geom("capsule" if rounded else "cylinder", (radius,), mat, ends=(*a, *b), mass=mass)

    # Vehicle axes. The rear window is in front of A. The side window runs
    # alongside B. Use local X,Y as the two axes for all printed surfaces.
    rear = 'quat=".70710678 .70710678 0 0"'
    side = 'quat=".5 .5 -.5 -.5"'

    def floor(left, right, front, back):
        box((left + right) / 2, (back + front) / 2, -0.878, right - left, back - front, 0.06, "plate")

    if mixed:
        # The powered aisle occupies the opening. Avoid duplicate wheel
        # contacts at z=-.848 by leaving its entire footprint to fleet.py.
        floor(-1.845, 0.510, -1.88, 1.46)
        floor(1.042, 1.505, -1.88, 1.46)
        floor(0.510, 1.042, -1.88, -0.86)
        floor(0.510, 1.042, 0.70, 1.46)
    else:
        floor(-1.845, 1.505, -1.88, 1.46)
    box(-0.17, -0.21, 1.673, 3.35, 3.34, 0.08, "light")
    box(-1.81, -0.21, 0.394, 0.07, 3.34, 2.55, "sage")
    box(-0.17, -1.867, 0.394, 3.35, 0.07, 2.55, "light")

    # Each wall is assembled as several steel panels around a clear opening.
    # The distant hills are drawn in the renderer's skybox, not in a screen overlay.
    def wall(is_rear, center, half):
        depth = 1.33 if is_rear else 1.405
        lo, hi = (-1.80, 1.42) if is_rear else (-1.34, 1.86)
        cut1, cut2 = center - half, center + half

        def panel(x, z, width, height, mat, out=0, thick=0.03):
            pos = (x, depth - out, z) if is_rear else (depth - out, -x, z)
            box(*pos, width, height, thick, mat, rear if is_rear else side)

        panel((lo + hi) * 0.5, -0.425, hi - lo, 0.91, "blue")
        panel((lo + hi) * 0.5, 0.125, hi - lo, 0.19, "sage")
        panel((lo + hi) * 0.5, 1.345, hi - lo, 0.65, "light")
        for e1, e2 in ((lo, cut1), (cut2, hi)):
            panel((e1 + e2) * 0.5, 0.62, e2 - e1, 0.8, "sage")
        for zz in (0.042, 1.302, 1.54):
            panel((lo + hi) * 0.5, zz, hi - lo, 0.055, "blue", 0.025)
            panel((lo + hi) * 0.5, zz + 0.008, hi - lo, 0.009, "nickel", 0.043, 0.003)
        # Nested glazed-enamel window frames and a hardwood sill.
        for b, mat, offset, thick in (
            (0.047, "light", 0.034, 0.04),
            (0.027, "shadow", 0.060, 0.034),
            (0.009, "steel", 0.079, 0.016),
        ):
            for q in (-1, 1):
                panel(center + q * half, 0.62, 2 * b, 0.8 + 2 * b, mat, offset, thick)
                panel(center, 0.62 + q * 0.4, 2 * half, 2 * b, mat, offset, thick)
        panel(center, 0.187, half * 2 + 0.16, 0.04, "rail", 0.088, 0.167)
        panel(center, 0.152, half * 2 + 0.14, 0.03, "blue", 0.085, 0.112)

        # Folded cloth blinds gathered on the ends of a brass rail.
        def rod(x1, z1, x2, z2, offset, rad, mat):
            def point(a, b):
                return (a, depth - offset, b) if is_rear else (depth - offset, -a, b)

            tube(point(x1, z1), point(x2, z2), rad, mat, True)

        rod(cut1 - 0.14, 1.085, cut2 + 0.14, 1.085, 0.158, 0.015, "brass")
        # Both ends are supported by metal standoffs on the window frame.
        for edge in (cut1 - 0.14, cut2 + 0.14):
            panel(edge, 1.085, 0.026, 0.042, "brass", 0.086, 0.145)
        for q in (-1, 1):
            k = center + q * (half + 0.021)
            xyz = (k, depth - 0.158, 0) if is_rear else (depth - 0.158, -k, 0)
            spin = "1 0 0 0" if is_rear else ".707106781 0 0 -.707106781"
            world.append(drape_panel(xyz, spin, (0 if is_rear else 2) + (q + 1) // 2))
            for i in range(6):
                u = k - 0.107 + i * 0.043
                rod(u, 1.061, u, 1.089, 0.158, 0.004, "brass")
            for j in range(5):
                panel(
                    center + q * (half + 0.268),
                    0.27 + j * 0.159,
                    0.021,
                    0.021,
                    "nickel",
                    0.027,
                    0.012,
                )
        if not is_rear:
            panel(center - 0.132, 0.62, 0.039, 0.78, "oxide", 0.052, 0.042)
            panel(center - 0.132, 0.62, 0.012, 0.78, "steel", 0.078, 0.01)
            panel(center - 0.132, 0.50, 0.035, 0.084, "shadow", 0.089, 0.026)

    section = "window"
    wall(True, -0.041, 0.666)
    wall(False, 0.21, 0.955)
    section = "beam"
    for x in (-1.46, -0.7, 0.03, 0.76, 1.32):
        box(x, -0.235, 1.599, 0.064, 3.27, 0.075, "weather")
        box(x, -0.235, 1.553, 0.03, 3.27, 0.018, "light")
    box(-0.19, 1.236, 1.47, 3.15, 0.16, 0.18, "blue")
    box(1.311, -0.233, 1.47, 0.167, 2.98, 0.18, "blue")

    # Same van, with a leg recess for the free-standing reader and a right aisle.
    section = "bench"
    xmin, xmax, ymin, ymax = (-0.886, 0.490, -0.696, 0.547) if mixed else (-0.945, 0.924, -0.696, 0.934)
    width, height = xmax - xmin, ymax - ymin
    centre = (xmax + xmin) / 2
    mid = (ymax + ymin) / 2
    box(
        centre,
        mid - (0.0135 if mixed else 0),
        -0.055,
        width + 0.054,
        height + (0.027 if mixed else 0.054),
        0.083,
        "wood",
    )
    # Hardwood edging only outside the worktop footprint. A continuous
    # layer immediately below the top would double the penalty force of
    # a fast ball striking the tabletop. Keep G1's rear edge flush.
    for x in (xmin - 0.0105, xmax + 0.0105):
        box(x, mid, -0.018, 0.021, height, 0.034, "rail")
    box(centre, ymin - 0.0105, -0.018, width + 0.042, 0.021, 0.034, "rail")
    if not mixed:
        box(centre, ymax + 0.0105, -0.018, width + 0.042, 0.021, 0.034, "rail")
    box(centre, mid, -0.002, width, height, 0.004, "laminate", skin=True)
    ytop = ymax if not mixed else ymax - 0.011
    for x in (xmin - 0.013, xmax + 0.013):
        tube((x, ymin, -0.012), (x, ytop, -0.012), 0.011, "nickel", True)
    for y in (ymin - 0.013,) if mixed else (ymin - 0.013, ymax + 0.013):
        tube((xmin, y, -0.012), (xmax, y, -0.012), 0.011, "nickel", True)
        box(centre, y, -0.05, width, 0.015, 0.018, "blue")
    for x in (xmin + 0.067, xmax - 0.068):
        for y in (ymin + 0.058, ymax - 0.058):
            box(x, y, -0.47, 0.095, 0.095, 0.747, "sage")
            box(x, y, -0.143, 0.115, 0.115, 0.096, "steel")
            box(x, y, -0.804, 0.112, 0.112, 0.088, "oxide")
    for sgn in [-1, 1]:
        y = mid + sgn * (height / 2 - 0.022)
        box(centre, y, 0.0005, width - 0.055, 0.024, 0.001, "ruler", skin=True)

    # Six shallow sheet-metal drawers, open at the top. Their empty space
    # is real, including the finger gap under each handle. Both banks share
    # a rail profile, but the back drawers occupy a deeper cabinet.
    def drawer(name, x, y, z, pitch, depth, h, travel):
        section_w = pitch - 0.032
        clear_h = h - 0.038
        joint = (
            f'type="slide" axis="0 -1 0" range="0 {travel}" '
            'damping="9" frictionloss="2.2" solreflimit=".009 1"'
        )
        with moving(name, (x, y, z), joint):
            # An 0.8 mm aluminium shell with a stiffened face. Interior
            # layers and runners are represented by the folded edge depth.
            mass = 2.16  # kg per square metre of sheet
            box(0, 0, 0, section_w, 0.014, h - 0.021, "weather", mass=0.32 + mass * section_w * h)
            box(
                0,
                depth / 2 + 0.007,
                -clear_h / 2,
                section_w,
                depth,
                0.006,
                "blue",
                mass=mass * section_w * depth,
            )
            box(0, depth + 0.004, 0, section_w, 0.006, clear_h, "blue", mass=mass * section_w * clear_h)
            for sign in (-1, 1):
                box(
                    sign * (section_w / 2 - 0.003),
                    depth / 2 + 0.004,
                    0,
                    0.006,
                    depth - 0.006,
                    clear_h,
                    "blue",
                    mass=0.06 + mass * depth * clear_h,
                )
                box(sign * 0.071, -0.025, 0.041, 0.018, 0.036, 0.019, "steel", mass=0.020)
            box(0, -0.046, 0.041, 0.165, 0.013, 0.020, "steel", mass=0.063)

    section = "bench_drawer"
    pitch = (width - 0.258) / 3
    box(centre, ymin + 0.107, -0.301, pitch * 3 + 0.012, 0.218, 0.012, "blue")
    box(centre, ymin + 0.207, -0.198, pitch * 3, 0.016, 0.197, "blue")
    for j in range(4):
        box(centre + (j - 1.5) * pitch, ymin + 0.100, -0.196, pitch * 0.018, 0.192, 0.199, "blue")
    for j in range(3):
        drawer(
            f"van_bench_drawer_{j}",
            centre + (j - 1) * pitch,
            ymin - 0.005,
            -0.196,
            pitch,
            0.18,
            0.19,
            0.142,
        )

    # Five bolted side lockers. The outer panel slides across the vented
    # inner half, staying clear of the narrow driving aisle even when open.
    section = "locker"
    for i in range(5):
        y = -1.282 + i * 0.508
        box(1.374, y, -0.431, 0.016, 0.508, 0.834, "blue")
        box(1.252, y, -0.840, 0.243, 0.508, 0.016, "blue")
        for sign in (-1, 1):
            box(1.250, y + sign * 0.249, -0.418, 0.251, 0.010, 0.819, "blue")
            box(1.110, y, -0.422 + sign * 0.400, 0.040, 0.504, 0.020, "steel")
        box(1.150, y + 0.117, -0.421, 0.018, 0.242, 0.777, "sage")
        for j in range(4):
            box(1.138, y + 0.128, -0.520 - j * 0.035, 0.008, 0.188, 0.012, "blue")
        # Mass from a folded 1 mm steel panel and a tubular pull.
        with moving(
            f"van_locker_{i}",
            (1.11, y - 0.121, -0.421),
            'type="slide" axis="0 1 0" range="0 .233" damping="8" frictionloss="2.8"',
        ):
            box(0, 0, 0, 0.018, 0.251, 0.774, "sage", mass=1.62)
            box(-0.053, -0.047, 0.21, 0.014, 0.016, 0.174, "nickel", mass=0.071)
            for sign in (-1, 1):
                box(-0.028, -0.047, 0.21 + sign * 0.077, 0.038, 0.018, 0.020, "oxide", mass=0.024)
            box(-0.0095, 0.037, 0.259, 0.001, 0.086, 0.041, "light", mass=0.002)
    box(1.238, -0.266, 0.012, 0.292, 2.568, 0.052, "rail")
    # A fixed rear ledge and the three drawers below the tool rack.
    section = "counter"
    box(-0.165, 1.185, -0.425, 2.95, 0.206, 0.846, "blue")
    box(-0.165, 1.179, 0.021, 2.96, 0.224, 0.046, "wood")
    box(-1.33, 0.968, -0.838, 0.622, 0.198, 0.020, "weather")
    box(-1.33, 0.966, 0.053, 0.631, 0.230, 0.051, "rail")
    for sign in (-1, 1):
        box(-1.33 + sign * 0.303, 0.968, -0.399, 0.016, 0.198, 0.857, "weather")
    for j, z in enumerate((-0.117, -0.403, -0.689)):
        drawer(f"van_rack_drawer_{j}", -1.33, 0.865, z, 0.596, 0.187, 0.274, 0.145)
        if j < 2:
            box(-1.33, 0.965, z - 0.143, 0.597, 0.192, 0.010, "blue")

    # Three color-coded metal filter housings screw into the header rail.
    # Their bottom cups and rigid retaining bar are bolted to the worktop.
    section = "filter"
    box(1.197, -0.553, 0.050, 0.175, 0.376, 0.024, "steel")
    for j in range(3):
        y = -0.44 - j * 0.113
        h = 0.169 + 0.028 * (j % 2)
        tube((1.183, y, 0.062), (1.183, y, 0.062 + h), 0.050, ("aqua", "yellow", "blue")[j])
        tube((1.183, y, 0.062 + h), (1.183, y, 0.082 + h), 0.051, "steel")
        tube((1.183, y, 0.106), (1.183, y, 0.158), 0.051, "light")
        tube((1.183, y, 0.127), (1.183, y, 0.132), 0.0515, "blue")
    box(1.114, -0.555, 0.095, 0.021, 0.377, 0.073, "wood")
    for y in (-0.73, -0.38):
        box(1.142, y, 0.080, 0.077, 0.018, 0.028, "steel")

    # Tool clips hold a permanently mounted bank of screwdriver bits and
    # hard plastic grips. The red housing is a sealed metal power unit.
    section = "toolboard"
    box(-1.315, 1.172, 0.610, 0.750, 0.917, 0.056, "blue", rear)
    box(-1.315, 1.131, 0.610, 0.719, 0.846, 0.028, "board", rear)
    for sign in (-1, 1):
        box(-1.315 + sign * 0.285, 1.257, 0.604, 0.054, 0.118, 0.865, "weather")
    for j, (length, clr) in enumerate(
        ((0.25, "red"), (0.27, "red"), (0.19, "aqua"), (0.20, "aqua"), (0.24, "yellow"))
    ):
        x = -1.537 + 0.085 * j
        tube((x, 1.064, 0.56), (x, 1.064, 0.56 + length), 0.009, "nickel")
        tube((x, 1.064, 0.47), (x, 1.064, 0.621), 0.025, clr, True)
        tube((x, 1.064, 0.596), (x, 1.064, 0.617), 0.029, "oxide")
        box(x, 1.095, 0.623, 0.058, 0.060, 0.014, "steel")
        for sign in (-1, 1):
            box(x + sign * 0.027, 1.060, 0.535, 0.008, 0.126, 0.022, "steel")
    for k in range(5):
        x = -1.55 + 0.128 * k
        tube((x, 1.122, 0.928), (x, 1.085, 0.928), 0.012, "brass")
    box(-1.303, 0.985, 0.225, 0.46, 0.188, 0.293, "red")
    box(-1.303, 0.985, 0.310, 0.47, 0.200, 0.016, "oxide")
    for q in (-1, 1):
        box(-1.303 + q * 0.155, 0.886, 0.31, 0.04, 0.018, 0.059, "steel")
        box(-1.303 + q * 0.09, 0.982, 0.387, 0.021, 0.031, 0.034, "steel")
        box(-1.303 + q * 0.174, 0.965, 0.088, 0.039, 0.208, 0.031, "steel")
    box(-1.303, 0.982, 0.410, 0.207, 0.034, 0.023, "oxide")

    # Instrument rack. The back plate is a 16 mm sheet rather than a block
    # filling the shelves. Align every module's feet to the shelf top.
    section = "rack"
    box(1.064, 1.249, 0.565, 0.472, 0.016, 1.042, "blue")
    for sign in (-1, 1):
        box(1.064 + sign * 0.227, 1.141, 0.565, 0.018, 0.204, 1.042, "blue")
    for z in (0.151, 0.498, 0.844, 1.073):
        box(1.064, 1.128, z, 0.437, 0.226, 0.025, "rail")
    # Four numbered, sealed aluminum instrument cartridges in a fixed rack.
    for i in range(4):
        x = 0.916 + i * 0.091
        box(x, 1.126, 0.6725, 0.078, 0.183, 0.324, ("red", "light", "aqua", "yellow")[i])
        box(x, 1.032, 0.733, 0.056, 0.005, 0.103, "light")
        for j in range(3):
            box(x, 1.029, 0.767 - 0.018 * j, 0.037, 0.003, 0.004, "blue")
        tube((x, 1.031, 0.558), (x, 1.036, 0.558), 0.014, "oxide")
    box(1.064, 1.217, 0.666, 0.413, 0.051, 0.183, "steel")
    section = "receiver"
    for dx in (-0.154, 0.154):
        for dy in (-0.056, 0.056):
            box(1.064 + dx, 1.135 + dy, 0.17825, 0.033, 0.026, 0.0295, "oxide")
    box(1.064, 1.135, 0.315, 0.403, 0.16, 0.244, "wood")
    box(1.064, 1.042, 0.315, 0.369, 0.027, 0.205, "shadow")
    for i in range(8):
        box(0.971, 1.023, 0.245 + i * 0.020, 0.141, 0.012, 0.008, "steel")
    box(1.133, 1.023, 0.347, 0.143, 0.013, 0.079, "glass")
    for j in range(8):
        box(1.072 + 0.017 * j, 1.012, 0.337, 0.002, 0.009, 0.025 if j % 2 else 0.041, "weather")
    for j, x in enumerate((1.104, 1.178)):
        tube((x, 1.025, 0.259), (x, 1.03, 0.259), 0.016, "nickel")
        with moving(
            f"van_tuner_{j}",
            (x, 1.010, 0.259),
            'type="hinge" axis="0 -1 0" range="-2.6 2.6" frictionloss=".005" damping=".006" solreflimit=".008 1"',
        ):
            tube((0, 0.014, 0), (0, -0.012, 0), 0.024, "nickel", mass=0.036)
            tube((0, -0.012, 0), (0, -0.017, 0), 0.018, "oxide", mass=0.012)
            box(0, -0.018, 0.009, 0.002, 0.002, 0.012, "brass", mass=0.0001)
    section = "sign"
    box(1.064, 1.133, 0.956, 0.399, 0.133, 0.199, "oxide")
    box(1.064, 1.061, 0.956, 0.38, 0.122, 0.011, "service", rear)

    # The overhead task lamp and two daylight openings. Main spot casts
    # directional shadows. The other sources provide soft broad fill.
    section = "ceiling"
    for x in (-0.43, 0.43):
        tube((x, 0.075, 1.60), (x, 0.075, 1.437), 0.011, "oxide")
    box(0, 0.075, 1.42, 1.13, 0.191, 0.073, "blue")
    box(0, 0.075, 1.38, 1.106, 0.179, 0.023, "steel")
    box(0, 0.075, 1.364, 1.06, 0.141, 0.013, "warm")
    for x in (-0.53, 0.53):
        box(x, 1.280, 1.167, 0.033, 0.072, 0.045, "nickel")
    box(0, 1.186, 1.167, 1.18, 0.118, 0.057, "oxide")
    box(0, 1.119, 1.167, 1.106, 0.027, 0.042, "warm")
    world.extend(
        [
            '<light name="van_task" type="spot" pos="-.356 -.192 1.29" dir=".275 .206 -1" cutoff="68" exponent="3" attenuation="1 0 .13" diffuse=".46 .42 .37" specular=".19 .17 .15" castshadow="true"/>',
            '<light name="van_side" type="directional" dir="-.67 .23 -.94" pos="1.23 -.17 .88" attenuation="1 0 .35" diffuse=".33 .385 .45" specular=".19 .23 .28" castshadow="false"/>',
            '<light name="van_tail" type="directional" dir="-.3 -.82 -.64" pos="-.05 1.21 .89" attenuation="1 0 .44" diffuse=".19 .22 .27" specular=".18 .2 .23" castshadow="false"/>',
            '<light name="van_fill" type="directional" dir=".8 .7 -.41" pos="-.98 -.87 .95" attenuation="1 0 .24" diffuse=".48 .46 .40" specular=".05 .06 .06" ambient=".24 .24 .25" castshadow="false"/>',
        ]
    )
    return "\n".join(assets), "\n".join(world)

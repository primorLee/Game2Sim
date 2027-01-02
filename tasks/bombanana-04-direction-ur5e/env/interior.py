"""Original static field-service van set for the local MuJoCo task.

These visual geoms do not move and cannot register task contacts. The physical
bench and all interactive props are provided by the scene builder. Dimensions
in this module are in metres and rotations are expressed as quaternions.
"""

from pathlib import Path
from xml.sax.saxutils import quoteattr

from .drapes import panel_asset

DECOR = Path(__file__).resolve().parent / "decor"


def _v(nums):
    return " ".join(f"{x:.6g}" for x in nums)


def parts(mixed=False):
    """Return two MJCF fragments: assets and static contents of worldbody."""
    assets = []
    world = []
    sky = quoteattr(str(DECOR / "montorfano.png"))
    assets.append(
        f'<texture name="van_sky" type="skybox" file={sky} gridsize="2 3" gridlayout="RLUDFB"/>'
    )
    for key in ("felt", "ash", "ruler", "pegboard", "enamel", "service", "plate", "blind"):
        ref = quoteattr(str(DECOR / f"{key}.png"))
        assets.append(f'<texture name="van_{key}" type="2d" file={ref}/>')

    def material(key, rgb, tex="", spec=0.19, shine=0.46, glow=0.0, scale=(1, 1)):
        mapping = f' texture="van_{tex}" texrepeat="{_v(scale)}"' if tex else ""
        color = _v([int(rgb[i : i + 2], 16) / 255 for i in (0, 2, 4)])
        assets.append(
            f'<material name="van_{key}" rgba="{color} 1" specular="{spec}" shininess="{shine}" emission="{glow}"{mapping}/>'
        )

    material("felt", "ffffff", "felt", 0.022)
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

    def geom(kind, size, material, pos=None, orientation="", ends=None):
        pose = f'fromto="{_v(ends)}"' if ends else f'pos="{_v(pos)}"'
        world.append(
            f'<geom type="{kind}" {pose} size="{_v(size)}" material="van_{material}" '
            f'group="2" contype="0" conaffinity="0" mass="0" {orientation}/>'
        )

    def box(x, y, z, dx, dy, dz, mat, orient=""):
        geom("box", (dx * 0.5, dy * 0.5, dz * 0.5), mat, (x, y, z), orient)

    def tube(a, b, radius, mat, rounded=False):
        geom("capsule" if rounded else "cylinder", (radius,), mat, ends=(*a, *b))

    # Vehicle axes. The rear window is in front of A. The side window runs
    # alongside B. Use local X,Y as the two axes for all printed surfaces.
    rear = 'quat=".70710678 .70710678 0 0"'
    side = 'quat=".5 .5 -.5 -.5"'
    across = 'quat=".70710678 0 0 .70710678"'
    box(-0.17, -0.21, -0.878, 3.35, 3.34, 0.06, "plate")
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
        # Nested seals and the hardwood sill.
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

        rod(cut1 - 0.14, 1.085, cut2 + 0.14, 1.085, 0.101, 0.015, "brass")
        for q in (-1, 1):
            k = center + q * (half + 0.021)
            xyz = (k, depth - 0.12, 0) if is_rear else (depth - 0.12, -k, 0)
            spin = "1 0 0 0" if is_rear else ".707106781 0 0 -.707106781"
            world.append(
                f'<geom type="mesh" mesh="gathered" material="van_blind" pos="{_v(xyz)}" quat="{spin}" group="2" contype="0" conaffinity="0" mass="0"/>'
            )
            for i in range(6):
                u = k - 0.107 + i * 0.043
                rod(u, 1.058, u, 1.089, 0.105, 0.006, "brass")
            panel(k + 0.010, 0.499, 0.131, 0.042, "wood", 0.153, 0.009)
            panel(k + 0.010, 0.503, 0.13, 0.026, "brass", 0.159, 0.004)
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
            panel(center - 0.132, 0.62, 0.039, 0.78, "rubber", 0.052, 0.042)
            panel(center - 0.132, 0.62, 0.012, 0.78, "steel", 0.078, 0.01)
            panel(center - 0.132, 0.50, 0.035, 0.084, "shadow", 0.089, 0.026)

    wall(True, -0.041, 0.666)
    wall(False, 0.21, 0.955)
    for x in (-1.46, -0.7, 0.03, 0.76, 1.32):
        box(x, -0.235, 1.599, 0.064, 3.27, 0.075, "weather")
        box(x, -0.235, 1.553, 0.03, 3.27, 0.018, "light")
    box(-0.19, 1.236, 1.47, 3.15, 0.16, 0.18, "blue")
    box(1.311, -0.233, 1.47, 0.167, 2.98, 0.18, "blue")

    # Same van, with a leg recess for the free-standing reader and a right aisle.
    xmin, xmax, ymin, ymax = (
        (-0.886, 0.490, -0.696, 0.547) if mixed else (-0.945, 0.924, -0.696, 0.934)
    )
    width, height = xmax - xmin, ymax - ymin
    centre = (xmax + xmin) / 2
    mid = (ymax + ymin) / 2
    box(centre, mid, -0.055, width + 0.054, height + 0.054, 0.083, "wood")
    box(centre, mid, -0.018, width + 0.042, height + 0.042, 0.034, "rail")
    box(centre, mid, -0.002, width, height, 0.004, "felt")
    for x in (xmin - 0.013, xmax + 0.013):
        tube((x, ymin, -0.012), (x, ymax, -0.012), 0.011, "nickel", True)
    for y in (ymin - 0.013, ymax + 0.013):
        tube((xmin, y, -0.012), (xmax, y, -0.012), 0.011, "nickel", True)
        box(centre, y, -0.05, width, 0.015, 0.018, "blue")
    for x in (xmin + 0.067, xmax - 0.068):
        for y in (ymin + 0.058, ymax - 0.058):
            box(x, y, -0.47, 0.095, 0.095, 0.747, "sage")
            box(x, y, -0.143, 0.115, 0.115, 0.096, "steel")
            box(x, y, -0.8, 0.112, 0.112, 0.08, "rubber")
    for sgn in [-1, 1]:
        y = mid + sgn * (height / 2 - 0.022)
        box(centre, y, 0.0005, width - 0.055, 0.024, 0.001, "ruler")
    for j in range(3):
        x = centre + (j - 1) * (width / 3 - 0.04)
        box(x, ymin + 0.085, -0.215, width / 3 - 0.06, 0.194, 0.212, "blue")
        box(x, ymin - 0.012, -0.211, width / 3 - 0.077, 0.016, 0.185, "weather")
        box(x, ymin - 0.045, -0.166, 0.158, 0.013, 0.021, "steel")
        for sx in (-1, 1):
            box(x + sx * 0.069, ymin - 0.029, -0.167, 0.017, 0.033, 0.022, "steel")
    # Van side cabinets. Sliding doors, recessed labels, latches and a vent.
    for i in range(5):
        y = -1.278 + i * 0.548
        box(1.231, y, -0.428, 0.30, 0.543, 0.834, "blue")
        box(1.073, y, -0.437, 0.023, 0.527, 0.777, "sage")
        box(1.055, y, -0.198, 0.016, 0.184, 0.036, "rubber")
        box(1.042, y, -0.192, 0.016, 0.155, 0.012, "steel")
        for j in range(4):
            box(1.058, y, -0.62 - j * 0.035, 0.01, 0.217, 0.012, "blue")
    box(1.25, -0.175, 0.012, 2.79, 0.275, 0.052, "rail", across)
    box(-0.212, 1.184, -0.42, 2.863, 0.229, 0.867, "blue")
    box(-0.212, 1.169, 0.021, 2.864, 0.232, 0.045, "wood")
    box(-1.33, 0.973, -0.389, 0.619, 0.194, 0.832, "weather")
    box(-1.33, 0.958, 0.053, 0.629, 0.235, 0.051, "rail")
    for z in (-0.125, -0.394, -0.664):
        box(-1.33, 0.873, z, 0.589, 0.014, 0.252, "blue")
        box(-1.33, 0.857, z + 0.079, 0.181, 0.016, 0.031, "steel")
    for j in (0, 1, 2):
        y = -0.44 - j * 0.113
        height = 0.169 + 0.028 * (j % 2)
        tube((1.169, y, 0.038), (1.169, y, 0.038 + height), 0.05, ("aqua", "yellow", "blue")[j])
        tube((1.169, y, 0.038 + height), (1.169, y, 0.058 + height), 0.051, "steel")
        tube((1.169, y, 0.106), (1.169, y, 0.158), 0.051, "light")
        tube((1.169, y, 0.127), (1.169, y, 0.132), 0.0515, "blue")
    box(1.078, -0.555, 0.078, 0.021, 0.377, 0.079, "wood")
    # Caddy on left. Screwdriver handles, pegs, and padded metal case.
    box(-1.273, 1.173, 0.61, 0.777, 0.917, 0.056, "blue", rear)
    box(-1.273, 1.137, 0.61, 0.708, 0.846, 0.028, "board", rear)
    for j, (length, clr) in enumerate(
        ((0.25, "red"), (0.27, "red"), (0.19, "aqua"), (0.20, "aqua"), (0.24, "yellow"))
    ):
        x = -1.523 + 0.085 * j
        tube((x, 1.08, 0.56), (x, 1.08, 0.56 + length), 0.009, "nickel")
        tube((x, 1.08, 0.47), (x, 1.08, 0.621), 0.025, clr, True)
        tube((x, 1.08, 0.596), (x, 1.08, 0.617), 0.029, "rubber")
        box(x, 1.111, 0.623, 0.058, 0.057, 0.014, "steel")
    for k in range(5):
        x = -1.507 + 0.128 * k
        tube((x, 1.122, 0.928), (x, 1.085, 0.928), 0.012, "brass")
    box(-1.29, 1.037, 0.226, 0.46, 0.25, 0.293, "red")
    box(-1.29, 1.024, 0.310, 0.47, 0.268, 0.016, "rubber")
    for q in (-1, 1):
        box(-1.29 + q * 0.155, 0.886, 0.31, 0.04, 0.018, 0.059, "steel")
    box(-1.29, 1.03, 0.399, 0.207, 0.034, 0.023, "rubber")
    for q in (-1, 1):
        box(-1.29 + q * 0.09, 1.03, 0.383, 0.021, 0.031, 0.034, "steel")

    # A low instrument shelf and field receiver by the right blind.
    box(0.99, 1.176, 0.607, 0.433, 0.198, 0.967, "blue")
    for z in (0.151, 0.498, 0.844, 1.073):
        box(0.99, 1.087, z, 0.46, 0.248, 0.025, "rail")
    for i in range(4):
        x = 0.837 + i * 0.082
        box(x, 1.044, 0.676, 0.071, 0.142, 0.317, ("red", "light", "aqua", "yellow")[i])
        box(x, 0.971, 0.733, 0.056, 0.005, 0.103, "light")
        for j in range(3):
            box(x, 0.967, 0.767 - 0.018 * j, 0.037, 0.003, 0.004, "blue")
        tube((x, 0.968, 0.558), (x, 0.972, 0.558), 0.014, "rubber")
    box(0.982, 1.06, 0.315, 0.403, 0.16, 0.244, "wood")
    box(0.982, 0.973, 0.315, 0.369, 0.027, 0.205, "shadow")
    for i in range(8):
        box(0.889, 0.954, 0.245 + i * 0.020, 0.141, 0.012, 0.008, "steel")
    box(1.058, 0.953, 0.347, 0.143, 0.013, 0.079, "glass")
    for j in range(8):
        box(0.997 + 0.017 * j, 0.942, 0.337, 0.002, 0.009, 0.025 if j % 2 else 0.041, "weather")
    for x in (1.03, 1.1):
        tube((x, 0.958, 0.259), (x, 0.927, 0.259), 0.024, "nickel")
        tube((x, 0.928, 0.259), (x, 0.924, 0.259), 0.017, "rubber")
    box(1.0, 0.978, 0.963, 0.399, 0.133, 0.177, "rubber")
    box(1.0, 0.906, 0.963, 0.38, 0.122, 0.01, "service", rear)

    # The overhead task lamp and two daylight openings. Main spot casts
    # directional shadows. The other sources provide soft broad fill.
    for x in (-0.43, 0.43):
        tube((x, 0.075, 1.60), (x, 0.075, 1.437), 0.011, "rubber")
    box(0, 0.075, 1.42, 1.13, 0.191, 0.073, "blue")
    box(0, 0.075, 1.38, 1.106, 0.179, 0.023, "steel")
    box(0, 0.075, 1.364, 1.06, 0.141, 0.013, "warm")
    box(0, 1.186, 1.167, 1.18, 0.118, 0.057, "rubber")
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

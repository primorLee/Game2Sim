"""What the cameras see: the counter with its hobs, the steaks, and the dishes in their finished look, two walls, the floor, and the lamps.

Everything here is drawn and nothing touches: no mass, no contact. dress() hides the plain boxes of env/scene.py and draws finished
shapes in their place, so the physics is the same with and without it. Lengths in meters. The pictures are in textures/, see ASSETS.md.
The tables and the guests are still plain boxes.
"""

import math
import xml.etree.ElementTree as ET
from pathlib import Path

from env.level import COUNTER_LONG, COUNTER_X, DEEP, TOP, WORK_X

TEXTURES = Path(__file__).resolve().parents[1] / "textures"
HIDDEN = "3"  # the group of shapes that are only touched. The TidyBot uses the same one
SURFACE = ("color", "normal", "orm")
MATERIALS = {  # size of one picture in meters, its files, color over the picture, metallic
    "floor": (1.6, [f"floor_{kind}" for kind in SURFACE], "1 1 1 1", 0),
    "oak": (0.9, [f"oak_{kind}" for kind in SURFACE], "1 .95 .88 1", 0),
    "tiles": (0.9, [f"tiles_{kind}" for kind in SURFACE], "1 1 1 1", 0),
    "plaster": (1.5, (None, "plaster_normal", "plaster_orm"), ".72 .68 .6 1", 0),
    "green paint": (2.5, (None, "steel_normal", "steel_orm"), ".17 .3 .22 1", 0),
    "dark paint": (2.5, (None, "steel_normal", "steel_orm"), ".05 .055 .05 1", 0),
    "steel": (0.8, (None, "steel_normal", "steel_orm"), ".36 .36 .36 1", 0.9),
    "brass": (0.8, (None, "steel_normal", "steel_orm"), ".72 .5 .2 1", 0.9),
    "iron": (0.25, (None, "plaster_normal", "plaster_orm"), ".035 .035 .037 1", 0.3),
    "glaze": (0.8, (None, None, None), ".86 .84 .78 1", 0),
    "blue glaze": (0.8, (None, None, None), ".05 .12 .3 1", 0),
    "rubber": (0.5, (None, "plaster_normal", "plaster_orm"), ".03 .03 .032 1", 0),
    **{f"steak {stage}": (0.12, (f"{stage.replace(' ', '_')}_color", None, None), "1 1 1 1", 0) for stage in ("raw", "rare", "medium", "well done", "burnt")},
}
ROUGH = {"glaze": 0.25, "blue glaze": 0.25, "steak raw": 0.5, "steak rare": 0.4, "steak medium": 0.5, "steak well done": 0.6, "steak burnt": 0.9}  # the others have a picture of it
ROLES = ("rgb", "normal", "orm")
LAMP_CD, BACK, EXPOSURE = "42000", "5500", "2.2"  # for the renderer Filament: candela of a lamp, the light thrown back, and the exposure in stops
EAST, WEST, SOUTH, NORTH, HIGH = 1.57, -2.1, -2.3, 2.1, 2.3  # the inner sides of the walls and their height. The south side is open for the camera
LAMPS = [(EAST - 0.3, y, -1) for y in (-0.9, 0.0, 0.9)] + [(WEST + 0.3, y, 1) for y in (-0.8, 0.8)]  # x, y, and the side to which it shines
LAMP_Z = 1.85


def text(numbers):
    return " ".join(f"{n:.6g}" for n in numbers)


class Shape:
    """Collects flat faces with their corners, normals, and places on the picture, and writes them as one mesh without mass."""

    def __init__(self, material, origin=(0.0, 0.0)):
        self.material, self.origin = material, origin
        self.points, self.normals, self.spots, self.faces = [], [], [], []

    def face(self, corners, normals=None, along=None, shift=(0.0, 0.0)):
        """A convex face, corners counterclockwise from outside. `along` is the axis that the grain of the picture follows."""
        a, b, c = corners[:3]
        u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
        flat = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        across = max(range(3), key=lambda i: abs(flat[i]))
        first, second = [i for i in range(3) if i != across]
        if along == second:
            first, second = second, first
        size, start = MATERIALS.get(self.material, (1.0,))[0], len(self.points)
        for k, point in enumerate(corners):
            self.points.append(point)
            self.normals.append(normals[k] if normals else flat)
            self.spots.append(((point[first] + shift[0]) / size, (-point[second] + shift[1]) / size))
        self.faces += [(start, start + k, start + k + 1) for k in range(1, len(corners) - 1)]

    def box(self, middle, half, round_by=0.003, along=None, shift=(0.0, 0.0), skip=()):
        """A box whose edges are rounded inside its own size. `skip` names sides nobody sees, such as (0, -1)."""
        def corner(axis, signs):
            return tuple(middle[i] + signs[i] * (half[i] - (0 if i == axis else round_by)) for i in range(3))

        def out(axis, sign):
            return tuple(float(sign) if i == axis else 0.0 for i in range(3))

        def add(corners, normals):
            a, b, c = corners[:3]
            u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
            turn = sum(n * w for n, w in zip([sum(n[i] for n in normals) for i in range(3)],
                                             (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])))
            step = 1 if turn > 0 else -1
            self.face(corners[::step], normals[::step], along, shift)

        for axis in range(3):
            p, q = [i for i in range(3) if i != axis]
            for sign in (1, -1):
                if (axis, sign) in skip:
                    continue
                signs = []
                for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                    s = [0, 0, 0]
                    s[axis], s[p], s[q] = sign, a, b
                    signs.append(s)
                add([corner(axis, s) for s in signs], [out(axis, sign)] * 4)
            for a in (1, -1):  # the edges along this axis, between the faces p and q
                for b in (1, -1):
                    low, high = [0, 0, 0], [0, 0, 0]
                    low[axis], high[axis] = -1, 1
                    low[p] = high[p] = a
                    low[q] = high[q] = b
                    add([corner(p, low), corner(p, high), corner(q, high), corner(q, low)], [out(p, a)] * 2 + [out(q, b)] * 2)
        for signs in ((a, b, c) for a in (1, -1) for b in (1, -1) for c in (1, -1)):
            add([corner(axis, signs) for axis in range(3)], [out(axis, signs[axis]) for axis in range(3)])

    def turned(self, middle, outline, sides=32):
        """A body of revolution around z. The outline lists (radius, height) from the bottom up, seen from outside."""
        x, y, z = middle
        for (r0, z0), (r1, z1) in zip(outline, outline[1:]):
            for k in range(sides):
                a, b = (2 * math.pi * (k + i) / sides for i in (0, 1))
                ring = [(r, h, t) for r, h, t in ((r0, z0, a), (r0, z0, b), (r1, z1, b), (r1, z1, a)) if r or t == a]
                length = math.hypot(r1 - r0, z1 - z0)
                normals = [((z1 - z0) / length * math.cos(t), (z1 - z0) / length * math.sin(t), (r0 - r1) / length) for _, _, t in ring]
                self.face([(x + r * math.cos(t), y + r * math.sin(t), z + h) for r, h, t in ring], normals)

    def into(self, root, body, name, called=None):
        """Hangs the shape on a body. Bodies that look alike share one mesh."""
        if root.find(f"asset/mesh[@name='{name}']") is None:
            mesh = ET.SubElement(root.find("asset"), "mesh", name=name, inertia="shell")
            for key, rows in (("vertex", self.points), ("normal", self.normals), ("texcoord", self.spots), ("face", self.faces)):
                mesh.set(key, " ".join(text(row) for row in rows))
        drawn = ET.SubElement(body, "geom", type="mesh", mesh=name, material=self.material, mass="0", contype="0", conaffinity="0", group="2")
        if called:
            drawn.set("name", called)


def dress(root, world, level, sizes):
    """Draws the finished parts. `sizes` holds the sizes of env/scene.py that the drawn shapes have to keep."""
    add_materials(root)
    floor = world.find("geom[@name='floor']")
    del floor.attrib["rgba"]
    floor.set("material", "floor")
    hide = add_counter(root, world) | add_hobs(root, world, level, sizes)
    for i in range(len(level.steaks)):
        hide |= add_steak(root, world.find(f"body[@name='steak{i}']"), i, sizes)
    for i in range(len(level.dishes)):
        hide |= add_dish(root, world.find(f"body[@name='dish{i}']"), sizes)
    for geom in world.iter("geom"):
        if geom.get("name") in hide:
            geom.set("group", HIDDEN)
    add_walls(root, world)
    add_shelf(root, world)
    add_lamps(root, world)


def add_materials(root):
    asset = root.find("asset")
    for name in sorted({file for _, files, _, _ in MATERIALS.values() for file in files if file}):
        space = {"colorspace": "sRGB"} if name.endswith("color") else {"colorspace": "linear"}
        ET.SubElement(asset, "texture", name=name, type="2d", file=str(TEXTURES / f"{name}.png"), **space)
    for name, (size, files, rgba, metallic) in MATERIALS.items():
        repeat = {"texuniform": "true", "texrepeat": text([1 / size] * 2)} if name == "floor" else {}
        material = ET.SubElement(asset, "material", name=name, rgba=rgba, metallic=str(metallic), roughness=str(ROUGH.get(name, 1)), specular=".3", shininess=".3", **repeat)
        for role, file in zip(ROLES, files):
            if file:
                ET.SubElement(material, "layer", texture=file, role=role)
    ET.SubElement(asset, "material", name="glow", rgba="1 .9 .72 1", emission="1")


def add_counter(root, world):
    """A worktop of oak on painted cabinets with doors. The worktop has the size of the plain box. The cabinets stand back under it."""
    top, paint, plinth, pulls = Shape("oak"), Shape("green paint"), Shape("dark paint"), Shape("brass")
    thick, back, doors = 0.04, 0.02, 6
    for k in range(3):  # three boards, with the grain along the counter
        long = COUNTER_LONG / 3
        top.box((COUNTER_X, (k - 1) * long, TOP - thick / 2), (DEEP / 2, long / 2, thick / 2), 0.003, 1, (0.37 * k, 0.21 * k))
    low, high, face = 0.1, TOP - thick, COUNTER_X - DEEP / 2 + back
    paint.box((COUNTER_X + back / 2, 0, (low + high) / 2), ((DEEP - back) / 2, COUNTER_LONG / 2 - back, (high - low) / 2), 0.003)
    plinth.box((COUNTER_X + 0.03, 0, low / 2), (DEEP / 2 - 0.05, COUNTER_LONG / 2 - 0.05, low / 2), 0.002)
    wide = (COUNTER_LONG - 2 * back) / doors
    for k in range(doors):
        y, z, half, tall = (k + 0.5 - doors / 2) * wide, (low + high) / 2, wide / 2 - 0.003, (high - low) / 2 - 0.004
        for side in (1, -1):  # a frame around a panel that lies deeper
            paint.box((face - 0.009, y + side * (half - 0.03), z), (0.009, 0.03, tall), 0.002)
            paint.box((face - 0.009, y, z + side * (tall - 0.03)), (0.009, half - 0.06, 0.03), 0.002)
        pull = y + (half - 0.03) * (1 if k % 2 == 0 else -1)
        pulls.box((face - 0.036, pull, high - 0.15), (0.004, 0.005, 0.06), 0.003)
        for up in (-0.045, 0.045):
            pulls.box((face - 0.026, pull, high - 0.15 + up), (0.009, 0.004, 0.004), 0.001)
    for shape, name in ((top, "look_worktop"), (paint, "look_cabinets"), (plinth, "look_plinth"), (pulls, "look_pulls")):
        shape.into(root, world, name)
    return {"counter"}


def add_hobs(root, world, level, sizes):
    """A ribbed plate of cast iron in a flat frame of steel, with a knob at the front of the worktop. The ribs end where the plain box ends."""
    half_x, half_y, half_z = sizes["griddle"]
    iron, steel, knobs, hide = Shape("iron"), Shape("steel"), Shape("dark paint"), set()
    for i, y in enumerate(level.hobs):
        steel.box((WORK_X, y, TOP + 0.0008), (half_x + 0.03, half_y + 0.035, 0.0008), 0.0005)
        iron.box((WORK_X, y, TOP + half_z - 0.001), (half_x, half_y, half_z - 0.001), 0.003)
        for k in range(-4, 5):
            iron.box((WORK_X + 0.0155 * k, y, TOP + 2 * half_z - 0.003), (0.003, half_y - 0.006, 0.003), 0.001)
        front = COUNTER_X - DEEP / 2
        knobs.box((front - 0.006, y, TOP - 0.02), (0.006, 0.014, 0.014), 0.005)
        steel.box((front - 0.0125, y, TOP - 0.014), (0.0006, 0.0015, 0.006), 0.0003)
        hide.add(f"hob{i}")
    for shape, name in ((iron, "look_griddles"), (steel, "look_frames"), (knobs, "look_knobs")):
        shape.into(root, world, name)
    return hide


def add_steak(root, body, i, sizes):
    """A cut of meat inside its plain box. In the middle of its long sides, where the fingers hold it, both are less than 1 mm apart."""
    a, b, c = sizes["steak"]
    meat, count = Shape("steak raw"), 56

    def edge(k, inset):
        """A rounded rectangle, a little uneven at its ends."""
        t = 2 * math.pi * k / count
        x, y = (math.copysign(abs(f(t)) ** 0.45, f(t)) for f in (math.cos, math.sin))
        uneven = 1 - 0.05 * abs(x) ** 3 * (1 + math.sin(3 * t + 1) * math.cos(2 * t))
        return ((a - inset) * x * uneven, (b - inset) * y * uneven)

    rings = [(0.009, -c), (0.003, -c + 0.003), (0.0, -c + 0.008), (0.0, c - 0.008), (0.002, c - 0.004), (0.006, c - 0.001), (0.011, c)]
    shift = (0.06, 0.06)  # the middle of the picture lies on the middle of the steak
    for (in0, z0), (in1, z1) in zip(rings, rings[1:]):
        for k in range(count):
            corners = [(*edge(k, in0), z0), (*edge(k + 1, in0), z0), (*edge(k + 1, in1), z1), (*edge(k, in1), z1)]
            length = math.hypot(z1 - z0, in1 - in0)
            normals = []
            for j in (k, k + 1, k + 1, k):
                (x0, y0), (x1, y1) = edge(j - 1, 0), edge(j + 1, 0)
                n = math.hypot(x1 - x0, y1 - y0)
                normals.append(((y1 - y0) / n * (z1 - z0) / length, (x0 - x1) / n * (z1 - z0) / length, (in1 - in0) / length))
            meat.face(corners, normals, shift=shift)
    meat.face([(*edge(k, rings[-1][0]), c) for k in range(count)], shift=shift)
    meat.face([(*edge(-k, rings[0][0]), -c) for k in range(count)], shift=shift)
    meat.into(root, body, "look_steak", f"look_steak{i}")
    return {f"steak{i}"}


def add_dish(root, body, sizes):
    """Glazed stoneware with a blue line, and its handle."""
    r, rim, floor = sizes["dish"]
    glaze, line, handle = Shape("glaze"), Shape("blue glaze"), Shape("rubber")
    glaze.turned((0, 0, 0), [(0, 0), (r - 0.006, 0), (r - 0.001, 0.005), (r, 0.01), (r, rim - 0.002), (r - 0.002, rim), (r - 0.004, rim), (r - 0.006, rim - 0.002),
                             (r - 0.006, floor + 0.004), (r - 0.010, floor), (0, floor)], 48)
    line.turned((0, 0, 0), [(r + 0.0002, rim - 0.009), (r + 0.0002, rim - 0.006)], 48)
    line.turned((0, 0, 0), [(r - 0.0062, rim - 0.005), (r - 0.0062, rim - 0.008)], 48)
    name = body.get("name")
    plain = body.find(f"geom[@name='{name.replace('dish', 'handle')}']")
    handle.box([float(n) for n in plain.get("pos").split()], [float(n) for n in plain.get("size").split()], 0.004)
    for shape, called in ((glaze, "look_dish"), (line, "look_line"), (handle, "look_handle")):
        shape.into(root, body, called)
    return {geom.get("name") for geom in body.findall("geom") if geom.get("name")}


def add_walls(root, world):
    """Tiles behind the counter and plaster above them and on the other walls. Nothing can touch them: the robot does not get behind the counter."""
    tiles, plaster, wood = Shape("tiles"), Shape("plaster"), Shape("oak")
    edge, thick = 1.3, 0.05
    middle, half = (SOUTH + NORTH) / 2, (NORTH - SOUTH) / 2
    tiles.box((EAST + thick, middle, edge / 2), (thick, half, edge / 2), 0.002)
    plaster.box((EAST + thick, middle, (edge + HIGH) / 2), (thick, half, (HIGH - edge) / 2), 0.002)
    plaster.box((WEST - thick, middle, HIGH / 2), (thick, half, HIGH / 2), 0.002)
    plaster.box(((EAST + WEST) / 2, NORTH + thick, HIGH / 2), ((EAST - WEST) / 2 + 2 * thick, thick, HIGH / 2), 0.002)
    wood.box((EAST - 0.006, middle, edge), (0.006, half, 0.012), 0.002, 1)
    wood.box((WEST + 0.006, middle, 0.05), (0.006, half, 0.05), 0.002, 1)
    wood.box(((EAST + WEST) / 2, NORTH - 0.006, 0.05), ((EAST - WEST) / 2, 0.006, 0.05), 0.002, 0)
    for shape, name in ((tiles, "look_tiles"), (plaster, "look_plaster"), (wood, "look_trim")):
        shape.into(root, world, name)


def add_shelf(root, world):
    """A shelf on the wall behind the counter with dishes and jars. It is higher than the hand ever gets over the counter."""
    wood, glaze, blue, steel, green, x, z = Shape("oak"), Shape("glaze"), Shape("blue glaze"), Shape("steel"), Shape("green paint"), EAST - 0.1, 1.42
    wood.box((x, 0, z), (0.1, 1.15, 0.0125), 0.003, 1)
    for y in (-0.9, 0.0, 0.9):
        steel.box((EAST - 0.004, y, z - 0.08), (0.004, 0.012, 0.07), 0.001)
        steel.box((x, y, z - 0.0165), (0.09, 0.012, 0.004), 0.001)
    up = z + 0.0125
    for y, high in ((-0.98, 5), (-0.74, 3)):  # piles of plates, none quite straight
        for k in range(high):
            glaze.turned((x + 0.003 * math.sin(5 * k + y), y + 0.004 * math.cos(3 * k), up + 0.011 * k), [(0.05, 0), (0.088, 0.012), (0.088, 0.016), (0.055, 0.005), (0, 0.005)], 40)
    for y, radius, tall, shape in ((-0.45, 0.045, 0.14, glaze), (-0.33, 0.04, 0.11, blue), (-0.2, 0.05, 0.16, green), (0.28, 0.042, 0.12, glaze), (0.39, 0.042, 0.12, blue)):
        shape.turned((x + 0.02 * math.sin(40 * y), y, up), [(0, 0), (radius - 0.004, 0), (radius, 0.005), (radius, tall - 0.02), (radius - 0.01, tall), (0, tall)], 32)
        wood.turned((x + 0.02 * math.sin(40 * y), y, up + tall), [(radius - 0.012, 0), (radius - 0.01, 0.02), (radius - 0.014, 0.024), (0, 0.024)], 32)
    for y, tall in ((0.66, 0.24), (0.75, 0.21)):  # bottles
        green.turned((x, y, up), [(0, 0), (0.032, 0), (0.034, 0.004), (0.034, tall * 0.6), (0.013, tall * 0.78), (0.013, tall), (0, tall)], 32)
    for shape, name in ((wood, "look_shelf"), (glaze, "look_plates"), (blue, "look_jars"), (steel, "look_brackets"), (green, "look_bottles")):
        shape.into(root, world, name)


def add_lamps(root, world):
    """Lamps on both walls. They are the only source of light. MuJoCo does not compute the light that floor and walls throw back, so a
    faint even light stands in for it."""
    for light in world.findall("light"):
        world.remove(light)
    visual = root.find("visual")
    ET.SubElement(visual, "headlight", active="0", ambient="0 0 0", diffuse="0 0 0", specular="0 0 0")
    metal, glass = Shape("dark paint"), Shape("glow")
    for x, y, side in LAMPS:
        wall = EAST if side < 0 else WEST
        metal.turned((x, y, LAMP_Z), [(0.11, 0), (0.1, 0.03), (0.05, 0.1), (0.025, 0.12), (0, 0.13)])
        metal.turned((x, y, LAMP_Z), [(0.045, 0.098), (0.097, 0.028), (0.11, 0)])
        metal.box(((x + wall) / 2, y, LAMP_Z + 0.125), (abs(wall - x) / 2, 0.008, 0.008), 0.003)
        metal.box((wall + side * 0.008, y, LAMP_Z + 0.125), (0.008, 0.04, 0.06), 0.004)
        glass.turned((x, y, LAMP_Z), [(0, 0.005), (0.03, 0.015), (0.042, 0.04), (0.035, 0.07), (0.02, 0.09)])
        ET.SubElement(world, "light", name=f"lamp{x:.2f}{y}", type="spot", pos=text((x, y, LAMP_Z + 0.02)), dir=f"{0.35 * side} 0 -1", cutoff="80", exponent="1", softness=".7",
                      diffuse=".6 .54 .45", specular=".12 .12 .1", ambient=".09 .085 .08", intensity=LAMP_CD, bulbradius=".05", range="9")
    metal.into(root, world, "look_lamps")
    glass.into(root, world, "look_glass")
    for geom in world.findall("geom"):
        if geom.get("mesh") in ("look_lamps", "look_glass"):
            geom.set("castshadow", "false")
    ET.SubElement(root.find("asset"), "texture", name="thrown back", type="cube", builtin="gradient", rgb1=".75 .71 .64", rgb2=".5 .46 .4", width="64", height="384")
    ET.SubElement(world, "light", name="thrown back", type="image", texture="thrown back", intensity=BACK, diffuse="0 0 0", specular="0 0 0", castshadow="false")
    root.find("custom/numeric[@name='filament.cg.exposure']").set("data", EXPOSURE)

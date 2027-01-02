"""What the cameras see: the counter with its hobs, the steaks, the dishes, the tables, and the guests in their finished look, the walls, the floor, and the lamps.

Everything here is drawn and nothing touches: no mass, no contact. dress() hides the plain boxes of env/scene.py and draws finished
shapes in their place, so the physics is the same with and without it. Lengths in meters. The pictures are in textures/, see ASSETS.md.
"""

import math
import xml.etree.ElementTree as ET
from pathlib import Path

from env.level import COUNTER_LONG, COUNTER_X, DEEP, SEAT, TABLE_LONG, TABLE_X, TOP, WORK_X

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
    "linen": (0.3, (None, "plaster_normal", "plaster_orm"), ".8 .76 .68 1", 0),
    "rust cloth": (0.3, (None, "plaster_normal", "plaster_orm"), ".5 .17 .07 1", 0),
    "blue wool": (0.15, (None, "plaster_normal", "plaster_orm"), ".07 .13 .26 1", 0),
    "mustard wool": (0.15, (None, "plaster_normal", "plaster_orm"), ".6 .36 .06 1", 0),
    "red wool": (0.15, (None, "plaster_normal", "plaster_orm"), ".42 .07 .06 1", 0),
    "grey wool": (0.15, (None, "plaster_normal", "plaster_orm"), ".4 .4 .38 1", 0),
    "lips": (1.0, (None, None, None), ".36 .1 .08 1", 0),
    "trousers": (0.15, (None, "plaster_normal", "plaster_orm"), ".06 .065 .09 1", 0),
    **{f"{shade} skin": (1.0, (None, None, None), rgba, 0) for shade, rgba in (("light", ".8 .52 .38 1"), ("tan", ".6 .34 .2 1"), ("dark", ".24 .12 .07 1"))},
    **{f"{shade} hair": (0.2, (None, "plaster_normal", "plaster_orm"), rgba, 0) for shade, rgba in (("black", ".025 .02 .02 1"), ("brown", ".13 .06 .03 1"), ("fair", ".55 .36 .14 1"), ("grey", ".42 .41 .4 1"))},
    "gravy": (1.0, (None, None, None), ".16 .065 .025 1", 0),
    "bristle": (0.05, (None, "plaster_normal", "plaster_orm"), ".78 .7 .5 1", 0),
    "rubber": (0.5, (None, "plaster_normal", "plaster_orm"), ".03 .03 .032 1", 0),
    **{f"steak {stage}": (0.12, (f"{stage.replace(' ', '_')}_color", None, None), "1 1 1 1", 0) for stage in ("raw", "rare", "medium", "well done", "burnt")},
}
ROUGH = {"lips": 0.6, "gravy": 0.35, "glaze": 0.25, "blue glaze": 0.25, "light skin": 0.55, "tan skin": 0.55, "dark skin": 0.5, "steak raw": 0.5, "steak rare": 0.4, "steak medium": 0.5, "steak well done": 0.6, "steak burnt": 0.9}  # the others have a picture of it
ROLES = ("rgb", "normal", "orm")
LAMP_CD, BACK, EXPOSURE = "42000", "5500", "2.2"  # for the renderer Filament: candela of a lamp, the light thrown back, and the exposure in stops
EAST, WEST, SOUTH, NORTH, HIGH = 1.57, -2.1, -2.3, 2.1, 2.3  # the inner sides of the walls and their height. The south wall has only its inner side, so the cameras of the videos look in through it
LAMPS = [(EAST - 0.3, y, -1) for y in (-0.9, 0.0, 0.9)] + [(WEST + 0.3, y, 1) for y in (-0.8, 0.8)]  # x, y, and the side to which it shines
LAMP_Z = 1.85
GUESTS = (("red wool", "light skin", "brown hair", "long"), ("blue wool", "dark skin", "black hair", "short"),
          ("mustard wool", "tan skin", "black hair", "bun"), ("grey wool", "light skin", "grey hair", "short"))  # two for each table: what they wear, and their hair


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

    def loft(self, rings, closed=True):
        """A smooth skin over rings with the same number of points each. An open one is a sheet. The normals point away from the middle of the rings."""
        count, normals = len(rings[0]), []
        for i, ring in enumerate(rings):
            before, after, row = rings[max(i - 1, 0)], rings[min(i + 1, len(rings) - 1)], []
            for k in range(count):
                p, q = ((k - 1) % count, (k + 1) % count) if closed else (max(k - 1, 0), min(k + 1, count - 1))
                u, v = [ring[q][j] - ring[p][j] for j in range(3)], [after[k][j] - before[k][j] for j in range(3)]
                n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
                size = math.hypot(*n) or 1.0
                row.append(tuple(c / size for c in n))
            normals.append(row)
        sign = 0.0
        for ring, row in zip(rings, normals):
            middle = [sum(point[j] for point in ring) / count for j in range(3)]
            sign += sum((point[j] - middle[j]) * n[j] for point, n in zip(ring, row) for j in range(3))
        turn = 1 if sign > 0 else -1
        for i in range(len(rings) - 1):
            for k in range(count if closed else count - 1):
                spots = [(i, k), (i, (k + 1) % count), (i + 1, (k + 1) % count), (i + 1, k)][::turn]
                self.face([rings[a][b] for a, b in spots], [tuple(turn * c for c in normals[a][b]) for a, b in spots])

    def ball(self, middle, radii, lean=0.0, sides=28, rows=14):
        """An ellipsoid. `lean` tips it around y, in radians."""
        rings = []
        for i in range(rows + 1):
            a, ring = math.pi * min(max(i / rows, 0.002), 0.998), []
            for k in range(sides):
                t = 2 * math.pi * k / sides
                x, y, z = radii[0] * math.sin(a) * math.cos(t), radii[1] * math.sin(a) * math.sin(t), -radii[2] * math.cos(a)
                ring.append((middle[0] + x * math.cos(lean) + z * math.sin(lean), middle[1] + y, middle[2] - x * math.sin(lean) + z * math.cos(lean)))
            rings.append(ring)
        self.loft(rings)

    def limb(self, path, sides=16, steps=8):
        """A round limb along points (x, y, z, radius), bent smoothly, with round ends."""
        line = []
        for i in range(len(path) - 1):
            a, b, c, d = path[max(i - 1, 0)], path[i], path[i + 1], path[min(i + 2, len(path) - 1)]
            for s in range(steps):
                t = s / steps
                line.append([0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(4)])
        line.append(list(path[-1]))
        rings, side = [], None
        for i, (*at, r) in enumerate(line):
            a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
            ahead = [b[j] - a[j] for j in range(3)]
            long = math.hypot(*ahead)
            ahead = [c / long for c in ahead]
            side = side or ([0.0, 0.0, 1.0] if abs(ahead[2]) < 0.8 else [1.0, 0.0, 0.0])
            along = sum(p * q for p, q in zip(side, ahead))
            side = [p - along * q for p, q in zip(side, ahead)]
            long = math.hypot(*side)
            side = [c / long for c in side]
            other = [ahead[1] * side[2] - ahead[2] * side[1], ahead[2] * side[0] - ahead[0] * side[2], ahead[0] * side[1] - ahead[1] * side[0]]
            end = {0: (-1, 1), len(line) - 1: (1, -1)}.get(i)
            caps = [(0.0, 1.0)] if end is None else [(end[0] * math.sin(w), math.cos(w)) for w in (0.0, 0.5, 1.0, 1.35, 1.565)][::end[0]]
            for out, wide in caps:
                rings.append([tuple(at[j] + r * (out * ahead[j] + wide * (math.cos(t) * side[j] + math.sin(t) * other[j])) for j in range(3))
                              for t in (2 * math.pi * k / sides for k in range(sides))])
        self.loft(rings)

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
        if i in level.dirty:
            hide |= add_dirt(root, world.find(f"body[@name='dish{i}']"), i, sizes)
    hide |= add_sink(root, world, level, sizes) | add_brush(root, world.find("body[@name='brush']"), sizes)
    for i, y in enumerate(level.tables):
        hide |= add_table(root, world, i, y, sizes)
        for side in (-1, 1):
            hide |= add_guest(root, world, i, y, side)
    hide |= add_eye(root, world.find("body[@name='base_link']"))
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


def add_dirt(root, body, i, sizes):
    """What is left of a meal: flat, uneven spots of gravy. env/world.py gives a spot the color of the dish once it is washed off."""
    floor = sizes["dish"][2]
    for k, (x, y, r) in enumerate(sizes["spots"]):
        spot, count = Shape("gravy"), 28
        rings = []
        for near, up in ((1.0, 0.0), (0.9, 0.0006), (0.5, 0.0009), (0.02, 0.001)):
            rings.append([(x + near * r * (1 + 0.16 * math.sin(3 * t + k) + 0.09 * math.sin(5 * t + 2 * k)) * math.cos(t),
                           y + near * r * (1 + 0.16 * math.sin(3 * t + k) + 0.09 * math.sin(5 * t + 2 * k)) * math.sin(t), floor + up) for t in (2 * math.pi * j / count for j in range(count))])
        spot.loft(rings)
        spot.into(root, body, f"look_dirt{k}", f"look_dirt{i}_{k}")
    return {geom.get("name") for geom in body.findall("geom") if geom.get("name", "").startswith("dirt")}


def add_sink(root, world, level, sizes):
    """A shallow sink of steel, let into the worktop, with a low edge, a drain, and a tap behind it."""
    (x0, x1), half, (wide, high), tap = sizes["sink"]
    steel, brass, dark, y, x = Shape("steel"), Shape("brass"), Shape("dark paint"), level.brush[1], (x0 + x1) / 2
    steel.box((x, y, TOP + 0.0003), ((x1 - x0) / 2, half, 0.0003), 0.0002)
    for side in (-1, 1):
        steel.box((x + side * (x1 - x0) / 2, y, TOP + high), (wide, half + wide, high), 0.003)
        steel.box((x, y + side * half, TOP + high), ((x1 - x0) / 2, wide, high), 0.003)
    dark.turned((x1 - 0.035, y, TOP), [(0.018, 0), (0.018, 0.0008), (0, 0.0008)])
    brass.turned((tap, y, TOP), [(0.024, 0), (0.024, 0.006), (0.014, 0.012), (0.012, 0.014)])
    brass.limb([(tap, y, TOP + 0.005, 0.012), (tap, y, TOP + 0.1, 0.012), (tap, y, TOP + 0.185, 0.012), (tap - 0.02, y, TOP + 0.2, 0.012), (tap - 0.11, y, TOP + 0.2, 0.012), (tap - 0.13, y, TOP + 0.19, 0.012), (tap - 0.13, y, TOP + 0.17, 0.012)])
    brass.limb([(tap, y, TOP + 0.05, 0.007), (tap, y + 0.03, TOP + 0.055, 0.006), (tap, y + 0.05, TOP + 0.06, 0.005)])
    for shape, name in ((steel, "look_sink"), (dark, "look_drain"), (brass, "look_tap")):
        shape.into(root, world, name)
    return {geom.get("name") for geom in world.findall("geom") if geom.get("name", "").startswith(("sink", "tap"))}


def add_brush(root, body, sizes):
    """A washing-up brush of wood with an upright handle. The bristles are a body of their own, because they bend."""
    wood, hair, (radius, half) = Shape("oak"), Shape("bristle"), sizes["bristles"]
    plain = body.find("geom[@name='brush']")
    wood.box([float(n) for n in plain.get("pos").split()], [float(n) for n in plain.get("size").split()], 0.005, 2)
    wood.turned((0, 0, 0), [(0, 0.022), (0.028, 0.022), (0.03, 0.025), (0.03, 0.031), (0.027, 0.035), (0, 0.035)], 40)
    for ring, count in ((0.0, 1), (0.25, 6), (0.5, 12), (0.75, 18), (0.95, 24)):
        for k in range(count):
            a = 2 * math.pi * k / count
            hair.box((ring * (radius - 0.002) * math.cos(a), ring * (radius - 0.002) * math.sin(a), 0.002), (0.0022, 0.0022, half + 0.002), 0.0006)
    wood.into(root, body, "look_brush")
    hair.into(root, body.find("body"), "look_bristles")
    return {"brush", "brush_head", "bristles"}


def add_table(root, world, i, y, sizes):
    """A table under a cloth that hangs to the floor, so that it looks as closed as the plain box is. The cloth has folds, which lie inside the
    box. On it a narrow runner, cutlery that is 2 mm high, and the button for the order as a push button of brass."""
    linen, runner, steel, green = Shape("linen"), Shape("rust cloth"), Shape("steel"), Shape("green paint")
    half_x, half_y, round_by, hem, count = DEEP / 2, TABLE_LONG / 2, 0.03, 0.012, 360
    straight_x, straight_y, arc = 2 * (half_x - round_by), 2 * (half_y - round_by), math.pi / 2 * round_by
    around = 2 * (straight_x + straight_y) + 4 * arc

    def edge(at, inset):
        """The point at a length along the edge of the table, which starts at the middle of the side of the robot."""
        at = (at + straight_y / 2) % around
        for turn, straight, out, wide in ((0, straight_y, half_x, half_y), (1, straight_x, half_y, half_x), (2, straight_y, half_x, half_y), (3, straight_x, half_y, half_x)):
            if at < straight:
                a, b = out - inset, at - straight / 2
            elif at < straight + arc:
                w = (at - straight) / round_by
                a, b = out - round_by + (round_by - inset) * math.cos(w), wide - round_by + (round_by - inset) * math.sin(w)
            else:
                at -= straight + arc
                continue
            return [(a, b), (-b, a), (-a, -b), (b, -a)][turn]

    def cloth(at, down, lift=0.0):
        """A point of the cloth so far below the top."""
        w = 2 * math.pi * at / around
        fold = 0.5 + 0.5 * math.sin(26 * w + 1.3 * math.sin(3 * w + i) + 0.8 * math.sin(7 * w))
        px, py = edge(at, (0.004 * math.exp(-down / 0.004) if down < 0.05 else 0.0) + 0.022 * fold * min(1.0, max(0.0, down - 0.01) / 0.5) ** 0.8 - lift)
        return (TABLE_X + px, y + py, TOP - down + lift * (down < 0.002))

    downs = [0.0, 0.0015, 0.004, 0.01, 0.03, 0.07, 0.13, 0.2, 0.3, 0.4, 0.5, 0.6, 0.68, TOP - hem]
    linen.loft([[cloth(around * k / count, down) for k in range(count)] for down in downs])
    linen.face([cloth(around * k / count, 0.0) for k in range(count)])
    half = 0.085
    strip = [half * (k / 12 - 1) for k in range(25)]
    runner.face([(TABLE_X - half_x + 0.006, y - half, TOP + 0.0006), (TABLE_X + half_x - 0.003, y - half, TOP + 0.0006), (TABLE_X + half_x - 0.003, y + half, TOP + 0.0006), (TABLE_X - half_x + 0.006, y + half, TOP + 0.0006)])
    runner.loft([[cloth(at, down, 0.0008) for at in strip] for down in (0.0, 0.0015, 0.004, 0.01, 0.03, 0.07, 0.13, 0.2, 0.26)], closed=False)
    for side in (-1, 1):
        middle = y + side * SEAT
        for off in (-0.125, 0.125):  # the guests sit at -x, so their handles point there
            steel.box((-1.2, middle + off, TOP + 0.001), (0.045, 0.004, 0.0008), 0.0005)
            if off < 0:
                steel.box((-1.115, middle + off, TOP + 0.001), (0.045, 0.008, 0.0008), 0.0005)
            else:
                steel.box((-1.145, middle + off, TOP + 0.001), (0.012, 0.011, 0.0008), 0.0005)
                for k in range(4):
                    steel.box((-1.108, middle + off + 0.0062 * (k - 1.5), TOP + 0.001), (0.028, 0.0015, 0.0008), 0.0005)
        green.box((-1.16, middle + 0.125, TOP + 0.0004), (0.105, 0.024, 0.0004), 0.0002)  # a folded napkin under the fork
    for shape, name in ((linen, "look_cloth"), (runner, "look_runner"), (steel, "look_cutlery"), (green, "look_napkins")):
        shape.into(root, world, f"{name}{i}")
    button = world.find(f"body[@name='button{i}']")
    radius, high = sizes["button"]
    brass, ring, x = Shape("brass"), Shape("dark paint"), float(button.get("pos").split()[0])
    brass.turned((0, 0, 0), [(0, -high / 2), (radius - 0.001, -high / 2), (radius, -high / 2 + 0.001), (radius, high / 2 - 0.008), (radius - 0.002, high / 2 - 0.004), (radius - 0.007, high / 2 - 0.001), (0, high / 2)], 40)
    ring.turned((x, y, TOP), [(radius + 0.008, 0), (radius + 0.008, 0.006), (radius + 0.005, 0.009), (radius + 0.001, 0.009), (radius + 0.001, 0)], 40)
    brass.into(root, button, "look_button")
    ring.into(root, world, f"look_ring{i}")
    return {f"table{i}", f"button{i}"}


def add_guest(root, world, i, y, side):
    """A guest on a chair, of our own design: round and simple, with the hands on the edge of the table."""
    wear, skin, hair, cut = GUESTS[(2 * i + (side + 1) // 2) % len(GUESTS)]
    wool, face, top, lips, wood, legs, dark = (Shape(name) for name in (wear, skin, hair, "lips", "oak", "trousers", "dark paint"))
    x, y = TABLE_X - 0.55, y + side * SEAT

    for a in (-0.16, 0.16):  # the chair
        wood.box((x + 0.17, y + a, 0.215), (0.016, 0.016, 0.215), 0.004, 2)
        wood.box((x - 0.17, y + a, 0.46), (0.014, 0.016, 0.46), 0.004, 2)
    wood.box((x, y, 0.435), (0.19, 0.185, 0.015), 0.006, 1)
    for z in (0.66, 0.76, 0.86):
        wood.box((x - 0.17, y, z), (0.009, 0.15, 0.028), 0.004, 1)

    def ring(z, deep, wide, ahead):
        """A rounded level line of the body."""
        return [(x + ahead + deep * math.copysign(abs(math.cos(t)) ** 0.85, math.cos(t)), y + wide * math.copysign(abs(math.sin(t)) ** 0.85, math.sin(t)), z) for t in (2 * math.pi * k / 36 for k in range(36))]

    wool.loft([ring(*line) for line in ((0.455, 0.001, 0.001, -0.02), (0.456, 0.09, 0.13, -0.02), (0.48, 0.112, 0.155, -0.02), (0.56, 0.115, 0.152, -0.02), (0.66, 0.108, 0.14, -0.015), (0.76, 0.108, 0.145, -0.01),
                                        (0.85, 0.106, 0.157, -0.01), (0.91, 0.096, 0.155, -0.012), (0.95, 0.078, 0.13, -0.014), (0.975, 0.062, 0.09, -0.012), (0.99, 0.052, 0.06, -0.01), (1.005, 0.05, 0.052, -0.008), (1.012, 0.044, 0.046, -0.008))])
    face.limb([(x - 0.008, y, 0.97, 0.038), (x, y, 1.06, 0.038)])
    head = (x + 0.012, y, 1.125)
    face.ball(head, (0.088, 0.08, 0.102), sides=48, rows=28)
    face.ball((head[0] + 0.088, y, head[2] - 0.012), (0.014, 0.011, 0.015))  # nose
    smile = []
    for k in range(-4, 5):  # it lies on the skin of the head
        off, z = 0.0062 * k, -0.052 + 0.00045 * k * k
        smile.append((head[0] + 0.088 * math.sqrt(1 - (off / 0.08) ** 2 - (z / 0.102) ** 2), y + off, head[2] + z, 0.0026))
    lips.limb(smile, 8, 2)
    for a in (-1, 1):
        face.ball((head[0] - 0.004, y + a * 0.081, head[2] - 0.008), (0.016, 0.009, 0.021), sides=14, rows=8)
        dark.ball((head[0] + 0.079, y + a * 0.031, head[2] + 0.014), (0.006, 0.0075, 0.0095), sides=14, rows=8)
        top.ball((head[0] + 0.078, y + a * 0.032, head[2] + 0.034), (0.006, 0.014, 0.003), sides=14, rows=8)
        wool.limb([(x - 0.012, y + a * 0.135, 0.915, 0.046), (x + 0.03, y + a * 0.178, 0.84, 0.043), (x + 0.1, y + a * 0.175, 0.79, 0.038), (x + 0.2, y + a * 0.135, 0.79, 0.034), (x + 0.265, y + a * 0.1, 0.788, 0.029)])
        face.limb([(x + 0.27, y + a * 0.098, 0.784, 0.021), (x + 0.3, y + a * 0.083, 0.776, 0.023), (x + 0.345, y + a * 0.064, 0.767, 0.015)])
        legs.limb([(x - 0.02, y + a * 0.075, 0.525, 0.072), (x + 0.16, y + a * 0.08, 0.525, 0.066), (x + 0.3, y + a * 0.08, 0.5, 0.058)])
        legs.limb([(x + 0.215, y + a * 0.08, 0.48, 0.056), (x + 0.2, y + a * 0.08, 0.28, 0.046), (x + 0.19, y + a * 0.08, 0.09, 0.04)])
        dark.limb([(x + 0.17, y + a * 0.08, 0.04, 0.038), (x + 0.235, y + a * 0.08, 0.034, 0.033)])
    top.ball((head[0] - 0.016, y, head[2] + 0.024), (0.092, 0.089, 0.096), -0.35, 64, 40)
    if cut == "long":
        top.loft([[(head[0] - 0.045 + deep * math.cos(t), y + wide * math.sin(t), z) for t in (2 * math.pi * k / 28 for k in range(28))]
                  for z, deep, wide in ((0.93, 0.001, 0.001), (0.932, 0.03, 0.07), (0.96, 0.042, 0.088), (1.04, 0.05, 0.096), (1.12, 0.055, 0.094), (1.18, 0.045, 0.07), (1.2, 0.001, 0.001))])
    if cut == "bun":
        top.ball((head[0] - 0.075, y, head[2] + 0.1), (0.042, 0.042, 0.04))
    for shape, name in ((wool, "wool"), (face, "skin"), (top, "hair"), (lips, "lips"), (wood, "chair"), (legs, "legs"), (dark, "shoes")):
        shape.into(root, world, f"look_{name}{i}{side}")
    return {geom.get("name") for geom in world.findall("geom") if geom.get("name", "").startswith(f"guest{i}{side}_")}


def add_eye(root, base):
    """The camera on the mast, with two lenses, and a foot for the mast. Nothing of it is in front of the point from which the camera sees."""
    case, glass = Shape("dark paint"), Shape("iron")
    x, y, z = (float(n) for n in base.find("geom[@name='eye']").get("pos").split())
    case.box((x - 0.004, y, z), (0.0125, 0.045, 0.0125), 0.005)
    case.turned((x, y, z - 0.03), [(0.012, 0), (0.016, 0.004), (0.016, 0.02)], 24)
    case.turned((x, y, 0.325), [(0.035, 0), (0.035, 0.006), (0.03, 0.01), (0.016, 0.012), (0.014, 0.04), (0.012, 0.042)], 32)
    for a in (-0.026, 0.026):
        glass.limb([(x, y + a, z, 0.008), (x + 0.003, y + a, z, 0.008)], 20, 1)
    case.into(root, base, "look_eye")
    glass.into(root, base, "look_lenses")
    return {"eye"}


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
    for shape, high, y in ((plaster, HIGH, SOUTH), (wood, 0.1, SOUTH + 0.012)):
        shape.face([(WEST - thick, y, 0), (WEST - thick, y, high), (EAST + thick, y, high), (EAST + thick, y, 0)])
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

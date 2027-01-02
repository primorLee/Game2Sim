"""What the cameras see: the counter with its hobs, the steaks, the dishes, the tables, and the guests in their finished look, the walls, the floor, and the lamps.

Everything here is drawn and nothing touches: no mass, no contact. dress() hides the plain boxes of env/scene.py and draws finished
shapes in their place, so the physics is the same with and without it. Lengths in meters. The pictures are in textures/, see ASSETS.md.
"""

import math
import xml.etree.ElementTree as ET
from itertools import chain
from pathlib import Path

from env.level import COUNTER_LONG, COUNTER_X, DEEP, SEAT, TABLE_LONG, TABLE_X, TOP, WORK_X

TEXTURES = Path(__file__).resolve().parents[1] / "textures"
HIDDEN = "3"  # the group of shapes that are only touched. The TidyBot uses the same one
SURFACE = ("color", "normal", "orm")
SKINS = (("light", ".8 .52 .38 1"), ("tan", ".6 .34 .2 1"), ("dark", ".24 .12 .07 1"))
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
    "eyeball": (1.0, (None, None, None), ".74 .7 .66 1", 0),
    "brown iris": (1.0, (None, None, None), ".09 .04 .02 1", 0),
    "blue iris": (1.0, (None, None, None), ".16 .25 .32 1", 0),
    "pupil": (1.0, (None, None, None), ".008 .008 .008 1", 0),
    "trousers": (0.15, (None, "plaster_normal", "plaster_orm"), ".06 .065 .09 1", 0),
    **{f"{shade} skin": (1.0, (None, None, None), rgba, 0) for shade, rgba in SKINS},
    **{f"{shade} face": (1.0, ("face_color", None, None), rgba, 0) for shade, rgba in SKINS},
    **{f"{shade} hair": (1.0, ("strands_color", None, None), rgba, 0) for shade, rgba in (("black", ".04 .03 .027 1"), ("brown", ".2 .09 .045 1"), ("grey", ".5 .49 .47 1"))},
    "gravy": (1.0, (None, None, None), ".16 .065 .025 1", 0),
    "bristle": (0.05, (None, "plaster_normal", "plaster_orm"), ".78 .7 .5 1", 0),
    "rubber": (0.5, (None, "plaster_normal", "plaster_orm"), ".03 .03 .032 1", 0),
    **{f"steak {stage}": (0.12, (f"{stage.replace(' ', '_')}_color", None, None), "1 1 1 1", 0) for stage in ("raw", "rare", "medium", "well done", "burnt")},
}
ROUGH = {"eyeball": 0.15, "brown iris": 0.15, "blue iris": 0.15, "pupil": 0.1, "light face": 0.55, "tan face": 0.5, "dark face": 0.45, "black hair": 0.5, "brown hair": 0.5, "grey hair": 0.6, "gravy": 0.35, "glaze": 0.25, "blue glaze": 0.25, "light skin": 0.55, "tan skin": 0.55, "dark skin": 0.5, "steak raw": 0.5, "steak rare": 0.4, "steak medium": 0.5, "steak well done": 0.6, "steak burnt": 0.9}  # the others have a picture of it
ROLES = ("rgb", "normal", "orm")
LAMP_CD, BACK, EXPOSURE = "42000", "5500", "2.2"  # for the renderer Filament: candela of a lamp, the light thrown back, and the exposure in stops
EAST, WEST, SOUTH, NORTH, HIGH = 1.57, -2.1, -2.3, 2.1, 2.3  # the inner sides of the walls and their height. The south wall has only its inner side, so the cameras of the videos look in through it
LAMPS = [(EAST - 0.3, y, -1) for y in (-0.9, 0.0, 0.9)] + [(WEST + 0.3, y, 1) for y in (-0.8, 0.8)]  # x, y, and the side to which it shines
LAMP_Z = 1.85
GUESTS = (  # two for each table: wool, skin, hair, its cut, iris, and the face: width of the head, of the jaw, size of the nose, of the lips, brows (0: low and heavy, 1: high and thin, with thicker lashes), age
    ("red wool", "light", "brown hair", "long", "blue iris", (0.97, 0.94, 0.85, 1.1, 1.0, 0.0)),
    ("blue wool", "dark", "black hair", "short", "brown iris", (1.0, 1.06, 1.15, 1.35, 0.0, 0.2)),
    ("mustard wool", "tan", "black hair", "bun", "brown iris", (0.98, 0.95, 0.9, 1.15, 1.0, 0.0)),
    ("grey wool", "light", "grey hair", "short", "blue iris", (1.02, 1.05, 1.2, 0.8, 0.0, 1.0)))
HEAD = 0.107  # half the height of a head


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

    def skin(self, rows, spots):
        """A smooth surface over a net of points, whose neighbors share their corners. Where the first and the last of a row are the same
        point, the surface closes there. `spots` are the places on the picture. Seen from outside, the rows go up and the points of a row to the right."""
        start, high, wide = len(self.points), len(rows), len(rows[0])
        closed = math.dist(rows[high // 2][0], rows[high // 2][-1]) < 1e-9
        for i, row in enumerate(rows):
            below, above = rows[max(i - 1, 0)], rows[min(i + 1, high - 1)]
            for k, point in enumerate(row):
                p, q = (k - 1 if k else (wide - 2 if closed else 0)), (k + 1 if k < wide - 1 else (1 if closed else k))
                u, v = [row[q][j] - row[p][j] for j in range(3)], [above[k][j] - below[k][j] for j in range(3)]
                n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
                long = math.hypot(*n) or 1.0
                self.points.append(point)
                self.normals.append(tuple(c / long for c in n) if math.hypot(*n) > 1e-14 else (0.0, 0.0, 1.0))
                self.spots.append(spots[i][k])
        for i in range(high - 1):
            for k in range(wide - 1):
                a = start + i * wide + k
                self.faces += [(a, a + 1, a + wide + 1), (a, a + wide + 1, a + wide)]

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
                numbers = tuple(chain.from_iterable(rows))
                mesh.set(key, " ".join(["%.6g"] * len(numbers)) % numbers)  # in one go, which is faster than text() for each row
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
            fat = normals[0][1] > 0.75 and normals[1][1] > 0.75 and abs(normals[0][2]) < 0.8  # one long side is the rim of fat, which fills the top of the picture
            meat.face(corners, normals, shift=(shift[0], 0.018) if fat else shift)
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


def between(table, at):
    """A smooth line through the points (place, value) of a table."""
    if at <= table[0][0]:
        return table[0][1]
    for (a, p), (b, q) in zip(table, table[1:]):
        if at <= b:
            t = (at - a) / (b - a)
            return p + (q - p) * t * t * (3 - 2 * t)
    return table[-1][1]


def bump(*parts):
    """A soft hill. Each part is a distance from its middle and its width."""
    return math.exp(-sum((far / wide) ** 2 for far, wide in parts))


class Head:
    """The shape of one head around its middle: x to the front, y to the side, z up. `face` is the last entry of GUESTS."""

    FRONT = ((-0.1, 0.15), (-0.085, 0.121), (-0.065, 0.0985), (-0.03, 0.087), (0.0, 0.084), (0.035, 0.09), (0.06, 0.094), (0.1, 0.1))
    BACK = ((-0.1, 0.034), (-0.085, 0.046), (-0.065, 0.057), (-0.045, 0.074), (0.0, 0.095), (0.06, 0.109), (0.1, 0.11))
    WIDE = ((-0.1, 0.07), (-0.085, 0.066), (-0.065, 0.0665), (-0.045, 0.069), (0.0, 0.073), (0.06, 0.083), (0.1, 0.085))

    def __init__(self, face):
        self.wide, self.jaw, self.nose, self.lips, self.brows, self.age = face

    def relief(self, y, z):
        """How far the face stands out over the smooth skull."""
        y, n, m, age = abs(y) / self.wide, self.nose, self.lips, self.age
        ridge = between(((-0.041, 0.0), (-0.035, 0.007), (-0.029, 0.0195), (-0.022, 0.0195), (0.0, 0.0105), (0.014, 0.0055), (0.03, 0.0)), z)
        out = ridge * n * bump((y, between(((-0.035, 0.0105), (-0.02, 0.0095), (0.0, 0.0065), (0.02, 0.008)), z) * (0.5 + 0.5 * n)))
        out += 0.0085 * n * bump((y - 0.0115 * n, 0.0052), (z + 0.03, 0.006))  # the wings of the nose
        out -= 0.011 * bump((y - 0.031, 0.015), (z - 0.005, 0.0105))  # the sockets
        out += (0.0022 - 0.0008 * self.brows) * bump((y - 0.029, 0.018), (z - 0.026, 0.009))
        out += 0.005 * bump((y - 0.043, 0.016), (z + 0.02, 0.014)) - 0.003 * bump((y - 0.045, 0.014), (z + 0.055, 0.016))  # the cheekbones and below them
        width = bump((y, 0.0215)) if y < 0.0215 else bump((y, 0.0215)) * bump((y - 0.0215, 0.006))
        out += 0.0035 * bump((y, 0.03), (z + 0.062, 0.018))  # the teeth behind the lips
        out += m * width * (0.0036 * bump((z + 0.0578 - 8 * y * y, 0.0042)) + 0.0046 * bump((z + 0.0692 - 8 * y * y, 0.0048)) - 0.0035 * bump((z + 0.0632 - 11 * y * y, 0.0016)))
        out -= 0.0016 * bump((y, 0.003), (z + 0.048, 0.006)) + 0.0022 * bump((y - 0.0265, 0.004), (z + 0.056, 0.005))  # above the lip, and the corners of the mouth
        out += 0.0055 * self.jaw * bump((y, 0.017), (z + 0.091, 0.012)) - 0.003 * bump((y, 0.016), (z + 0.0795, 0.005))  # the chin
        fold = 0.024 + 0.35 * max(0.0, -0.03 - z)  # from the nose to the corner of the mouth
        out -= (0.0007 + 0.0014 * age) * bump((y - fold, 0.0028), (z + 0.045, 0.013))
        out -= 0.0012 * age * bump((y - 0.03, 0.013), (z + 0.0135, 0.0025))  # bags under the eyes
        for line in (0.042, 0.05, 0.058):
            out -= 0.0006 * age * bump((y, 0.03), (z - line - 0.002 * math.sin(90 * y), 0.0013))
        return out

    def at(self, turn, z, over=0.0, relief=True):
        """The point of the skin in the direction `turn` from the front, or `over` it."""
        s = math.sqrt(max(1e-6, 1 - (z / HEAD) ** 2))
        wide = between(self.WIDE, z) * self.wide * (self.jaw if z < -0.05 else 1 + (self.jaw - 1) * max(0.0, -z / 0.05))
        x, y = (between(self.FRONT, z) if math.cos(turn) > 0 else between(self.BACK, z)) * s * math.cos(turn), wide * s * math.sin(turn)
        if relief and math.cos(turn) > 0:
            x += self.relief(y, z) * min(1.0, 3 * math.cos(turn))
        long = math.hypot(x, y, z)
        return tuple(c * (1 + over / long) for c in (x, y, z))

    def front(self, y, z):
        """The point of the face at a place seen from the front."""
        s = math.sqrt(1 - (z / HEAD) ** 2)
        return self.at(math.asin(max(-1.0, min(1.0, y / (between(self.WIDE, z) * self.wide * s)))), z)


def turns(count):
    """Directions once around the head, closer together at the face."""
    return [t - 0.45 * math.sin(t) for t in (2 * math.pi * k / count - math.pi for k in range(count + 1))]


def add_head(at, head, cut, face, hair, white, iris, pupil):
    def put(point):
        return tuple(a + b for a, b in zip(at, point))

    heights = [-HEAD * math.cos(math.pi * (0.006 + 0.988 * i / 110)) for i in range(111)]
    face.skin([[put(head.at(t, z)) for t in turns(96)] for z in heights], [[(0.5 + t / (2 * math.pi), 0.5 - z / (2 * HEAD)) for t in turns(96)] for z in heights])

    # the hair: a shell over the skull, which dips under the skin where no hair grows
    thick, lines = {"short": (0.011, ((0.0, 0.066), (0.55, 0.068), (0.85, 0.058), (1.15, 0.035), (1.3, -0.006), (1.45, -0.006), (1.55, 0.026), (1.85, 0.026), (2.05, -0.03), (2.5, -0.068), (3.2, -0.07))),
                    "bun": (0.0085, ((0.0, 0.068), (0.5, 0.064), (0.9, 0.05), (1.2, 0.022), (1.4, 0.004), (1.55, 0.024), (1.85, 0.022), (2.05, -0.03), (2.5, -0.062), (3.2, -0.065))),
                    "long": (0.0125, ((0.0, 0.074), (0.35, 0.066), (0.75, 0.05), (1.05, 0.016), (1.3, -0.03), (1.5, -0.09), (3.2, -0.1)))}[cut]
    knot = {"short": (-0.5, 0.87), "bun": (-0.49, 0.87), "long": (0.05, 1.0)}[cut]  # the strands start here

    def strand(point):
        """The place on the picture of the strands: around the crown, and away from it."""
        long = math.hypot(*point)
        x, y, z = (c / long for c in point)
        up, ahead = x * knot[0] + z * knot[1], x * knot[1] - z * knot[0]
        return math.atan2(y, ahead) / (2 * math.pi), math.acos(max(-1.0, min(1.0, up))) / math.pi

    rows, spots = [], []
    for i in range(91):
        z, row, places = -HEAD * math.cos(math.pi * (0.006 + 0.988 * i / 90)), [], []
        for t in turns(160):
            around, away = strand(head.at(t, z, relief=False))
            line = between(lines, abs(t)) + (0.0003 if cut == "bun" else 0.0008) * (math.sin(41 * t) + math.sin(67 * t + 1))
            grown = (z - line) / 0.011
            lock = 0.5 * math.sin(2 * math.pi * 23 * around + 5 * away) + 0.5 * math.sin(2 * math.pi * 37 * around + 9 * away + 1)
            full = thick * min(1.0, (0.2 if cut == "bun" else 0.4) + 0.12 * max(grown, 0.0)) + 0.0011 * lock
            over = full * min(1.0, max(0.0, grown)) ** 0.5 if grown > 0 else 0.016 * max(-1.0, grown)
            row.append(put(head.at(t, z, over, relief=False)))
            places.append((2 * around, away))
        rows.append(row)
        spots.append(places)
    hair.skin(rows, spots)
    if cut == "bun":
        rows, spots, (x, _, z) = [], [], put((-0.066, 0, 0.116))
        for i in range(25):
            a = math.pi * (0.01 + 0.98 * i / 24)
            rows.append([(x + 0.034 * math.sin(a) * math.cos(t) * (1 + 0.05 * math.sin(3 * t + 5 * a)), 0.034 * math.sin(a) * math.sin(t) * (1 + 0.05 * math.sin(3 * t + 5 * a)) + at[1], z - 0.033 * math.cos(a)) for t in (2 * math.pi * k / 48 for k in range(49))])
            spots.append([(k / 48 + 0.5 * i / 24, i / 24) for k in range(49)])
        hair.skin(rows, spots)
    if cut == "long":
        rows, spots, count = [], [], 120
        for i in range(41):  # it falls behind the ears over the back
            f = i / 40
            z, row = 0.045 - 0.235 * (1 - f), []
            for k in range(count + 1):
                t = 2 * math.pi * k / count - math.pi
                lock = 0.5 * math.sin(17 * t + 2.5 * f) + 0.5 * math.sin(29 * t - 2 * f)
                near = math.sin(math.pi / 2 * min(1.0, (f + 0.005) / 0.12)) * (0.9 + 0.1 * math.sin(3.2 * f))
                deep, wide = (0.052 + 0.002 * lock) * near, (0.0885 + 0.003 * lock) * near
                row.append(put((-0.034 - 0.02 * (1 - f) + deep * math.cos(t) * (1.0 if math.cos(t) < 0 else 0.75), wide * math.sin(t), z)))
            rows.append(row)
            spots.append([(3 * k / count, 0.9 - 0.8 * f) for k in range(count + 1)])
        hair.skin(rows, spots)

    for a in (-1, 1):
        if cut != "long":  # the ear: its rim, its bowl, and the lobe
            def ear(x, z, out):
                return put((-0.004 + x - 0.2 * z, a * (0.0715 * head.wide + out), -0.004 + z))

            net = []
            for away in (0.0, 0.25, 0.5, 0.68, 0.8, 0.9, 1.0, 1.03, 1.0, 0.85):  # from the bowl over the rim to the back
                row = []
                for w in (2 * math.pi * k / 40 for k in range(41)):
                    lobe = max(0.0, -math.sin(w)) ** 2
                    rise = between(((0.0, 0.0045), (0.5, 0.0055), (0.68, 0.0075), (0.9, 0.0115), (1.03, 0.0095)), away) - 0.002 * lobe * (away > 0.6)
                    if len(net) > 7:
                        rise = (0.0065, -0.006)[len(net) - 8]
                    row.append(ear(0.0005 + away * (0.014 - 0.0035 * lobe) * math.cos(w) - 0.003 * lobe * away, away * 0.0265 * math.sin(w), rise + 0.004 * (1 - math.cos(w)) / 2))
                net.append(row[::a])
            pale(face, lambda: face.skin(net, [[(0, 0)] * 41] * len(net)))
            pale(face, lambda: face.ball(ear(0.0105, -0.003, 0.008), (0.004, 0.0035, 0.006), sides=12, rows=8))

        # the eye: a ball with iris and pupil, and two lids that turn over it
        side, up, r = a * 0.031 * head.wide, 0.005, 0.0122
        middle = (head.front(side, up)[0] - 0.0062, side, up)
        white.ball(put(middle), (r, r, r), sides=24, rows=16)
        for shape, radius, half in ((iris, r + 0.0003, 0.47), (pupil, r + 0.0005, 0.2)):
            rings = [[put((middle[0] + radius * math.cos(w), middle[1] + radius * math.sin(w) * math.cos(t), middle[2] + radius * math.sin(w) * math.sin(t))) for t in (2 * math.pi * k / 24 for k in range(25))] for w in (half, half * 0.6, half * 0.3, 0.001)]
            shape.skin(rings, [[(0, 0)] * 25] * 4)

        def lid(b, w, radius):
            return put((middle[0] + radius * math.cos(b) * math.cos(w), middle[1] + radius * math.sin(b), middle[2] + radius * math.cos(b) * math.sin(w)))

        across = [(k / 20 - 1) * 1.35 for k in range(41)]
        for upper, wide_open in ((True, 0.36), (False, -0.3)):
            net = []
            for step in range(13):
                row = []
                for b in across:
                    edge = wide_open * max(0.0, 1 - (b / 1.02) ** 2) + 0.06 * a * b
                    w = edge + (1.75 if upper else -1.75) * max(0, step - 1) / 11
                    row.append(lid(b, w, r - 0.0002 if step == 0 else r + 0.0014))
                net.append(row)
            net = net if upper else net[::-1]
            pale(face, lambda: face.skin(net, [[(0, 0)] * 41] * 13))
        lashes = [(*lid(b, 0.36 * max(0.0, 1 - (b / 1.02) ** 2) + 0.06 * a * b, r + 0.0015), 0.00075 + 0.0003 * head.brows) for b in (across[k] for k in range(9, 32, 2))]
        pupil.limb(lashes, 6, 2)

        rows = []  # the brow lies on the skin
        for k in range(25):
            f = k / 24
            y, z = a * (0.0145 + 0.032 * f) * head.wide, 0.0275 + 0.0015 * head.brows + 0.0028 * math.sin(2.6 * f) - 0.0045 * f * f
            half = (0.0031 - 0.0009 * head.brows) * min(1.0, 0.55 + 3 * f) * (1 - f ** 3) + 0.0003
            rows.append([put(tuple(c + d for c, d in zip(head.front(y, z + half * v), (lift, 0, 0)))) for v, lift in ((-1, -0.0004), (-0.6, 0.0009), (0, 0.0014), (0.6, 0.0009), (1, -0.0004))])
        rows = [list(row) for row in zip(*rows)]
        rows = rows if a > 0 else [row[::-1] for row in rows]
        hair.skin(rows, [[(0.02 * i + 0.01 * k, 0.05 * k) for k in range(25)] for i in range(5)])


def pale(shape, draw):
    """Draws a part in the plain color of the skin: a place at the back of the head on the picture of the face."""
    start = len(shape.spots)
    draw()
    shape.spots[start:] = [(0.03, 0.5)] * (len(shape.spots) - start)


def add_hand(shape, x, y, side):
    """A hand that lies relaxed on the edge of the table. It starts at the wrist and points to the front and a little to the middle."""
    wrist, ahead = (x + 0.262, y + side * 0.101, 0.786), (0.91, -side * 0.415)

    def at(long, wide, z):
        """A point so far along the hand and to the side of the thumb."""
        return (wrist[0] + long * ahead[0] - wide * 0.415, wrist[1] + long * ahead[1] - side * wide * ahead[0], z)

    rings = []
    for long, wide, half, high, z in ((-0.012, 0.0, 0.019, 0.0165, 0.787), (0.005, 0.0, 0.0195, 0.0155, 0.785), (0.02, 0.001, 0.024, 0.0155, 0.781), (0.037, 0.001, 0.0285, 0.015, 0.778), (0.054, 0.0, 0.0305, 0.0135, 0.776), (0.066, -0.001, 0.0295, 0.011, 0.774), (0.073, -0.001, 0.025, 0.007, 0.772)):
        rings.append([at(long, wide + half * math.copysign(abs(math.cos(t)) ** 0.8, math.cos(t)), z + high * math.sin(t) * (1 + 0.1 * math.cos(3 * t))) for t in (2 * math.pi * k / 28 for k in range(28))])
    shape.loft(rings)
    for wide, start, long, r, spread in ((0.0215, 0.058, 0.9, 0.0082, 0.1), (0.0072, 0.063, 1.0, 0.0085, 0.02), (-0.0075, 0.061, 0.94, 0.0081, -0.05), (-0.0215, 0.054, 0.75, 0.007, -0.14)):
        bones = [(start, 0.775, r * 1.08), (start + 0.021 * long, 0.7785, r), (start + 0.034 * long, 0.776, r * 1.03), (start + 0.047 * long, 0.768, r * 0.93), (start + 0.057 * long, 0.7605, r * 0.86)]
        shape.limb([(*at(along, wide + spread * (along - start), z), thick) for along, z, thick in bones], 12, 5)
    shape.limb([(*at(0.012, 0.014, 0.778), 0.0125), (*at(0.03, 0.03, 0.772), 0.0115), (*at(0.047, 0.0385, 0.766), 0.0092), (*at(0.066, 0.0405, 0.7605), 0.0082)], 12, 5)


def add_guest(root, world, i, y, side):
    """A guest on a chair, of our own design, with the hands on the edge of the table."""
    wear, shade, hair, cut, iris, features = GUESTS[(2 * i + (side + 1) // 2) % len(GUESTS)]
    wool, skin, face, top, white, irises, pupils, wood, legs, dark = (Shape(name) for name in (wear, f"{shade} skin", f"{shade} face", hair, "eyeball", iris, "pupil", "oak", "trousers", "dark paint"))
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
                                        (0.85, 0.106, 0.157, -0.01), (0.9, 0.097, 0.163, -0.012), (0.935, 0.083, 0.15, -0.014), (0.96, 0.07, 0.118, -0.014), (0.98, 0.06, 0.08, -0.014), (0.995, 0.054, 0.058, -0.013),
                                        (1.008, 0.0535, 0.0545, -0.012), (1.02, 0.054, 0.0545, -0.012), (1.026, 0.0515, 0.052, -0.012), (1.024, 0.047, 0.048, -0.012), (1.0, 0.043, 0.044, -0.012))])
    skin.limb([(x - 0.016, y, 0.96, 0.045), (x - 0.014, y, 1.02, 0.043), (x - 0.01, y, 1.09, 0.045)], 28)
    add_head((x + 0.004, y, 1.137), Head(features), cut, face, top, white, irises, pupils)
    for a in (-1, 1):
        wool.limb([(x - 0.012, y + a * 0.112, 0.902, 0.046), (x - 0.006, y + a * 0.146, 0.883, 0.05), (x + 0.04, y + a * 0.18, 0.825, 0.043), (x + 0.1, y + a * 0.175, 0.793, 0.0385), (x + 0.2, y + a * 0.135, 0.79, 0.032), (x + 0.252, y + a * 0.107, 0.788, 0.0265)])
        wool.limb([(x + 0.245, y + a * 0.11, 0.788, 0.0285), (x + 0.266, y + a * 0.1, 0.787, 0.0275)], 20, 3)  # the cuff
        add_hand(skin, x, y, a)
        legs.limb([(x - 0.02, y + a * 0.075, 0.525, 0.072), (x + 0.16, y + a * 0.08, 0.525, 0.066), (x + 0.3, y + a * 0.08, 0.5, 0.058)])
        legs.limb([(x + 0.215, y + a * 0.08, 0.48, 0.056), (x + 0.2, y + a * 0.08, 0.28, 0.046), (x + 0.19, y + a * 0.08, 0.09, 0.04)])
        dark.limb([(x + 0.17, y + a * 0.08, 0.04, 0.038), (x + 0.235, y + a * 0.08, 0.034, 0.033)])
    for shape, name in ((wool, "wool"), (skin, "skin"), (face, "skin_face"), (top, "hair"), (white, "eyes"), (irises, "irises"), (pupils, "pupils"), (wood, "chair"), (legs, "legs"), (dark, "shoes")):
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

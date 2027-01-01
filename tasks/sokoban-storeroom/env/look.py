"""What the cameras see: brick walls, a worn floor, painted steel, a sliding door, wooden crates, goods around
the room, the base of the robot, and eight lamps.

Everything here is drawn and nothing touches: no mass, no contact. dress() hides the plain boxes of env/scene.py and draws finished
shapes in their place, so the physics is the same with and without it. Lengths in meters. The pictures are in textures/, see ASSETS.md.
"""

import math
import xml.etree.ElementTree as ET
from pathlib import Path

TEXTURES = Path(__file__).resolve().parents[1] / "textures"
HIDDEN = "3"  # the group of shapes that are only touched. The Panda uses the same one
MATERIALS = {  # size of one picture in meters, its files, color over the picture, metallic
    "floor": (3.0, ("floor_color", "floor_normal", "floor_orm"), "1 1 1 1", 0),
    "brick": (1.5, ("brick_color", "brick_normal", "brick_orm"), "1 1 1 1", 0),
    "coping": (2.7, ("coping_color", "coping_normal", "coping_orm"), "1 1 1 1", 0),
    "planks": (1.9, ("planks_color", "planks_normal", "planks_orm"), "1 1 1 1", 0),
    "board": (0.5, ("board_color", "board_normal", "board_orm"), "1 .97 .92 1", 0),
    "blue steel": (2.5, (None, "steel_normal", "steel_orm"), ".06 .2 .5 1", 0),
    "gray steel": (2.5, (None, "steel_normal", "steel_orm"), ".13 .14 .15 1", 0),
    "white steel": (2.5, (None, "steel_normal", "steel_orm"), ".62 .64 .64 1", 0),
    "rubber": (0.5, (None, "floor_normal", "floor_orm"), ".03 .03 .032 1", 0),
    "zinc": (2.5, (None, "steel_normal", "steel_orm"), ".55 .55 .53 1", 0.9),
    "yellow paint": (0.9, ("yellow_color", "steel_normal", "steel_orm"), "1 1 1 1", 0),
    "green paint": (0.9, (None, "floor_normal", "floor_orm"), ".16 .8 .3 1", 0),
    "drum": (2.5, (None, "steel_normal", "steel_orm"), ".05 .2 .32 1", 0),
    "carton": (1.0, (None, "board_normal", "board_orm"), ".5 .34 .2 1", 0),
}
ROLES = ("rgb", "normal", "orm")
LAMPS, LAMP_Y, LAMP_Z, MASTS = (-4.2, -1.7, 1.1, 3.4), (-4.3, 7.6), 3.2, (-6.75, 5.9)  # x from the doorway, y in the room. Nothing hangs over the hall, so its view from above is free
LAMP_CD, BACK, EXPOSURE = "420000", "5000", "2.5"  # for the renderer Filament: candela of a lamp, the light thrown back, and the exposure in stops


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

    def into(self, root, body, name):
        """Hangs the shape on a body. Bodies that look alike share one mesh."""
        if root.find(f"asset/mesh[@name='{name}']") is None:
            mesh = ET.SubElement(root.find("asset"), "mesh", name=name, inertia="shell")
            for key, rows in (("vertex", self.points), ("normal", self.normals), ("texcoord", self.spots), ("face", self.faces)):
                mesh.set(key, " ".join(text(row) for row in rows))
        ET.SubElement(body, "geom", type="mesh", mesh=name, material=self.material, mass="0", contype="0", conaffinity="0", group="2")


def dress(root, world, level, sizes):
    """Draws the room. `sizes` holds the sizes of env/scene.py that the drawn shapes have to keep."""
    add_materials(root)
    floor, door = world.find("geom[@name='floor']"), level.places[0]
    del floor.attrib["rgba"]
    floor.set("material", "floor")
    hide = add_walls(root, world) | add_doorway(root, world, door, sizes) | add_base(root, world.find("body[@name='base']"))
    hide |= add_door(root, world.find("body[@name='door']"), world, level, sizes)
    add_goods(root, world)
    add_building(root, world)
    for i in range(len(level.crates)):
        hide |= add_crate(root, world.find(f"body[@name='crate{i}']"), sizes)
    for i, place in enumerate(level.places):
        add_mark(root, world, place, f"look_mark{i}")
    for geom in world.iter("geom"):
        if geom.get("name") in hide:
            geom.set("group", HIDDEN)
    add_lamps(root, world, door)


def add_materials(root):
    asset = root.find("asset")
    for name in sorted({file for _, files, _, _ in MATERIALS.values() for file in files if file}):
        space = {"colorspace": "sRGB"} if name.endswith("color") else {"colorspace": "linear"}
        ET.SubElement(asset, "texture", name=name, type="2d", file=str(TEXTURES / f"{name}.png"), **space)
    for name, (size, files, rgba, metallic) in MATERIALS.items():
        repeat = {"texuniform": "true", "texrepeat": text([1 / size] * 2)} if name == "floor" else {}
        material = ET.SubElement(asset, "material", name=name, rgba=rgba, metallic=str(metallic), roughness="1", specular=".2", shininess=".3", **repeat)
        for role, file in zip(ROLES, files):
            if file:
                ET.SubElement(material, "layer", texture=file, role=role)
    ET.SubElement(asset, "material", name="glow", rgba="1 .93 .8 1", emission="1")


def add_walls(root, world):
    """Brick up to a coping of concrete slabs, one slab per cell. The bricks run on from cell to cell."""
    bricks, slabs, hide = Shape("brick"), Shape("coping"), set()
    thick = 0.06
    for geom in world.findall("geom"):
        name = geom.get("name") or ""
        if not name.startswith("wall_"):
            continue
        x, y = (int(part) for part in name.split("_")[1:])
        hide.add(name)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = (x + 0.5 * (dx - dy), y + 0.5 * (dy + dx)), (x + 0.5 * (dx + dy), y + 0.5 * (dy - dx))
            bricks.face([(*b, 0), (*a, 0), (*a, 1.006 - thick), (*b, 1.006 - thick)])  # up behind the rounded edge of the slab
        slabs.box((x, y, 1 - thick / 2), (0.5, 0.5, thick / 2), 0.006, shift=(0.37 * x, 0.61 * y))
    bricks.into(root, world, "look_bricks")
    slabs.into(root, world, "look_coping")
    return hide


def add_doorway(root, world, door, sizes):
    """Guides of painted sheet steel on both sides of the doorway, and the two steel posts at its inner end."""
    guides, posts, bolts, hide = Shape("yellow paint"), Shape("gray steel"), Shape("zinc"), set()
    for side in (1, -1):
        foot = [(door[0] + min(a, 0.498), door[1] + side * b) for a, b in sizes["jamb"]][::side]  # 2 mm behind the face of the post
        middle = [sum(p[i] for p in foot) / len(foot) for i in (0, 1)]
        top = [tuple(p[i] + 0.004 * (1 if middle[i] > p[i] else -1) for i in (0, 1)) for p in foot]
        for k in range(len(foot)):
            n = (k + 1) % len(foot)
            guides.face([(*foot[k], 0), (*foot[n], 0), (*foot[n], 0.996), (*foot[k], 0.996)])
            guides.face([(*foot[k], 0.996), (*foot[n], 0.996), (*top[n], 1), (*top[k], 1)])
        guides.face([(*p, 1) for p in top])
        x, y, half, high = door[0] + 0.415, door[1] + side * (sizes["frame"] / 2 + 0.1), (0.085, 0.1), sizes["height"]
        posts.box((x, y, high / 2), (*half, high / 2), 0.006)
        for a in (-1, 1):
            for b in (-1, 1):
                bolts.turned((x + a * 0.055, y + b * 0.07, high), [(0.011, 0), (0.011, 0.004), (0.006, 0.006), (0, 0.006)], 6)
        hide |= {f"jamb{side}", f"frame{side}"}
        for along in (-0.1, 0.25):  # bolts that hold the sheet to the wall, on its top
            bolts.turned((door[0] + along, door[1] + side * 0.44, 1), [(0.012, 0), (0.012, 0.004), (0.007, 0.006), (0, 0.006)], 6)
    guides.into(root, world, "look_guides")
    posts.into(root, world, "look_posts")
    bolts.into(root, world, "look_bolts")
    return hide


def add_door(root, body, world, level, sizes):
    """The sliding door: a ribbed sheet in a steel frame, its handle, and the rail above it. All of it that moves lies inside what is touched,
    except the hangers, which are higher than any crate."""
    (thin, half, high), hide = sizes["door"], {g.get("name") for g in body.findall("geom")}
    sheet, frame, handle, rail = Shape("blue steel"), Shape("gray steel"), Shape("yellow paint"), Shape("zinc")
    sheet.box((0, 0, 0), (thin - 0.008, half - 0.03, high - 0.03), 0.002)
    for side in (1, -1):
        frame.box((0, side * (half - 0.03), 0), (thin, 0.03, high), 0.003)
        frame.box((0, 0, side * (high - 0.03)), (thin, half - 0.061, 0.03), 0.003)
        rail.box((0, side * (half - 0.15), high + 0.035), (0.004, 0.025, 0.035), 0.001)
    frame.box((0, 0, 0.0), (thin, half - 0.061, 0.03), 0.003)
    for k in range(-4, 5):
        if k:
            for middle, tall in ((-high / 2, high / 2 - 0.05), (high / 2, high / 2 - 0.05)):
                sheet.box((0, k * 0.09, middle), (thin - 0.002, 0.014, tall), 0.003)
    for geom in body.findall("geom"):
        if geom.get("name") != "door":
            handle.box([float(n) for n in geom.get("pos").split()], [float(n) for n in geom.get("size").split()], 0.004)
    handle.box((-thin + 0.001, 0, float(body.find("geom[@name='door_bar']").get("pos").split()[2])), (0.002, 0.045, 0.1), 0.001)
    for shape, name in ((sheet, "look_sheet"), (frame, "look_door_frame"), (handle, "look_door_handle"), (rail, "look_hangers")):
        shape.into(root, body, name)
    x, y = level.places[0]
    beam, middle = Shape("gray steel"), y + level.slide * sizes["way"] / 2
    beam.box((x + sizes["door_at"], middle, 2 * high + 0.1), (0.022, half + sizes["way"] / 2 + 0.02, 0.022), 0.003)
    for end in (-1, 1):  # two brackets on the coping hold the rail
        at = middle + end * (half + sizes["way"] / 2 - 0.02)
        beam.box((x + sizes["door_at"] + 0.09, at, 2 * high + 0.1), (0.09, 0.02, 0.012), 0.002)
        beam.box((x - 0.36, at, 1 + high + 0.05 - 0.5), (0.02, 0.02, high + 0.05 - 0.5), 0.002)
    beam.into(root, world, "look_rail")
    return hide


def add_goods(root, world):
    """What stands around the room: racks with cartons, drums, and pallets. All of it is behind the walls, where no robot and no crate gets to."""
    steel, wood, drums, cartons, rims = Shape("gray steel"), Shape("board"), Shape("drum"), Shape("carton"), Shape("zinc")
    for k, (x, y, turn) in enumerate(((0.2, 6.55, 0), (2.3, 6.55, 0), (-2.35, 1.0, 1), (-2.35, 3.3, 1))):  # racks
        def put(shape, a, b, z, wide, deep, tall, round_by=0.003, **more):
            middle, size = ((x + a, y + b, z), (wide, deep, tall)) if not turn else ((x + b, y + a, z), (deep, wide, tall))
            shape.box(middle, size, round_by, **more)

        for a in (-0.95, 0.95):
            for b in (-0.3, 0.3):
                put(steel, a, b, 0.95, 0.025, 0.025, 0.95)
        for n, z in enumerate((0.15, 0.8, 1.45)):
            put(wood, 0, 0, z, 0.93, 0.32, 0.015, along=1 if turn else 0, shift=(0.3 * n + k, 0.7 * k))
            at = -0.85
            for j in range(4):
                wide, deep, tall = (0.15 + 0.013 * ((3 * j + 5 * n + 2 * k) % 6), 0.2 + 0.01 * ((j + n + k) % 5), 0.12 + 0.022 * ((2 * j + n + 3 * k) % 6))
                if at + 2 * wide > 0.92:
                    break
                if (j + 2 * n + k) % 7 != 3:
                    put(cartons, at + wide, 0.01 * ((j + k) % 3 - 1), z + 0.015 + tall, wide, deep, tall, 0.004, shift=(j, n))
                at += 2 * wide + 0.05
    for k, (x, y) in enumerate(((9.2, -0.9), (9.85, -0.9), (9.5, -1.5), (4.2, 6.5), (4.85, 6.6))):
        drums.turned((x, y, 0), [(0.28, 0), (0.29, 0.02), (0.29, 0.28), (0.3, 0.3), (0.29, 0.32), (0.29, 0.56), (0.3, 0.58), (0.29, 0.6), (0.29, 0.86), (0.28, 0.88)])
        rims.turned((x, y, 0), [(0.28, 0.88), (0.265, 0.88), (0.265, 0.865), (0.0001, 0.865)])
        rims.turned((x + 0.15, y, 0.865), [(0.03, 0), (0.03, 0.015), (0.0001, 0.015)], 12)
    for x, y, many in ((9.4, 5.2, 5), (1.0, -1.7, 3), (3.4, -1.75, 6)):  # pallets
        for n in range(many):
            z, off = 0.144 * n, 0.015 * (n % 3 - 1)
            for b in (-0.35, 0, 0.35):
                wood.box((x + off, y + b, z + 0.05), (0.6, 0.05, 0.05), 0.003, 0, (0.4 * n, b))
            for a in range(7):
                wood.box((x + off - 0.54 + 0.18 * a, y, z + 0.122), (0.06, 0.4, 0.011), 0.003, 1, (0.21 * a, 0.3 * n))
    for shape, name in ((steel, "look_racks"), (wood, "look_wood"), (drums, "look_drums"), (cartons, "look_cartons"), (rims, "look_rims")):
        shape.into(root, world, name)


def add_building(root, world):
    """The hall around the room: brick walls on a concrete foot, with steel columns. Higher than the robot and lower than the camera of the videos."""
    brick, foot, steel, (west, east), (south, north), high = Shape("brick"), Shape("coping"), Shape("gray steel"), (-6.0, 13.0), (-6.5, 10.5), 4.4
    middle, half = ((west + east) / 2, (south + north) / 2), ((east - west) / 2, (north - south) / 2)
    for axis, side in ((0, 1), (0, -1), (1, 1), (1, -1)):
        other, at = 1 - axis, [0, 0, 0]
        at[axis], at[other] = middle[axis] + side * (half[axis] + 0.1), middle[other]
        for shape, low, tall, thick in ((foot, 0, 0.3, 0.13), (brick, 0.3, high - 0.3, 0.1)):
            size = [0, 0, tall / 2]
            size[axis], size[other] = thick, half[other] + 0.1
            shape.box((at[0], at[1], low + tall / 2), size, 0.004)
        for k in range(-2, 3):
            post = list(at)
            post[axis], post[other] = middle[axis] + side * (half[axis] - 0.12), middle[other] + k * half[other] / 2.1
            steel.box((post[0], post[1], high / 2), (0.09, 0.09, high / 2), 0.008)
    for shape, name in ((brick, "look_far_bricks"), (foot, "look_far_foot"), (steel, "look_columns")):
        shape.into(root, world, name)


def add_mark(root, world, place, name):
    """A storage place: a painted frame with stripes, in place of the plain green plate."""
    plate = next(g for g in world.findall("geom") if g.get("name") is None and g.get("pos", "").split()[:2] == [f"{n:.6g}" for n in place])
    plate.set("group", HIDDEN)
    paint, half, wide, z = Shape("green paint"), 0.29, 0.05, 0.0015
    x, y = place

    def strip(*corners):
        paint.face([(x + a, y + b, z) for a, b in corners])

    inner = half - wide
    strip((-half, -half), (half, -half), (half, -inner), (-half, -inner))
    strip((-half, inner), (half, inner), (half, half), (-half, half))
    strip((-half, -inner), (-inner, -inner), (-inner, inner), (-half, inner))
    strip((inner, -inner), (half, -inner), (half, inner), (inner, inner))
    for k in range(-2, 3):  # slanted stripes, cut off at the frame
        ends = []
        for s in (-0.02, 0.02):
            low, high = max(-inner, -inner - 0.16 * k - s), min(inner, inner - 0.16 * k - s)
            ends.append([(low, low + 0.16 * k + s), (high, high + 0.16 * k + s)])
        if ends[0][0][0] < ends[0][1][0] and ends[1][0][0] < ends[1][1][0]:
            strip(ends[0][0], ends[0][1], ends[1][1], ends[1][0])
    paint.into(root, world, name)


def add_crate(root, crate, sizes):
    """A crate of pine: boards around every side, planks 8 mm behind them. The fingers meet boards only, which lie in the contact faces."""
    half, high, deep = sizes["width"] / 2, sizes["height"] / 2, 0.008
    boards, planks, screws, handles, hide = Shape("board"), Shape("planks"), Shape("zinc"), Shape("blue steel"), set()
    planks.box((0, 0, 0), (half - deep, half - deep, high - deep), 0.002)
    post, rail, t = 0.045, 0.05, 0.011  # half widths of the boards, and half of their thickness
    count = 0
    for axis in (0, 1):
        for side in (1, -1):
            def put(across, z, wide, tall, along):
                nonlocal count
                middle, size = [0, 0, z], [0, 0, tall]
                middle[axis], middle[1 - axis] = side * (half - t), across
                size[axis], size[1 - axis] = t, wide
                count += 1
                boards.box(middle, size, 0.003, along, (0.173 * count, 0.117 * count))

            edge = half - (0 if axis == 0 else 2 * t)  # the boards of one pair of sides end behind those of the other
            for end in (1, -1):
                put(end * (edge - post), 0, post, high, 2)
                put(0, end * (high - rail), edge - 2 * post - 0.001, rail, 1 - axis)
            put(0, 0, 0.07, high - 2 * rail - 0.001, 2)
            for across in (edge - post, -(edge - post), 0):
                for z in (high - rail, rail - high):
                    for d in (-0.02, 0.02):
                        screw(screws, axis, side, half, across + d, z + d)
    for k in range(5):  # the lid
        y = (k - 2) * 2 * half / 5
        boards.box((0, y, high - t), (half - 2 * t, half / 5 - 0.002, t), 0.003, 0, (0.31 * k, 0.23 * k))
    boards.into(root, crate, "look_boards")
    planks.into(root, crate, "look_planks")
    for geom in crate.findall("geom"):
        name = geom.get("name") or ""
        if name == crate.get("name"):
            hide.add(name)
        elif name[:3] in ("bar", "top", "low"):
            hide.add(name)
            handles.box([float(n) for n in geom.get("pos").split()], [float(n) for n in geom.get("size").split()], 0.004)
    for side in (1, -1):
        for up in (0.09, -0.09):
            handles.box((side * (half + 0.001), 0, sizes["bar_z"] - high + up), (0.002, 0.045, 0.028), 0.001)
            for d in (-0.033, 0.033):
                screw(screws, 0, side, half + 0.003, d, sizes["bar_z"] - high + up)
    handles.into(root, crate, "look_handles")
    screws.into(root, crate, "look_screws")
    return hide


def add_base(root, base):
    """The base: a painted cover, a rubber bumper around it, and wheels below, all inside the box that is touched."""
    cover, rubber, steel = Shape("white steel"), Shape("rubber"), Shape("gray steel")
    cover.box((0, 0, 0.2), (0.235, 0.235, 0.097), 0.02)
    steel.box((0, 0, 0.3), (0.14, 0.14, 0.005), 0.002)
    rubber.box((0, 0, 0.13), (0.25, 0.25, 0.03), 0.012)
    steel.box((0, 0, 0.085), (0.2, 0.15, 0.03), 0.004)
    for x in (0.155, -0.155):
        for y in (0.2, -0.2):
            start = len(rubber.points)
            rubber.turned((0, 0, 0), [(0.055, -0.022), (0.072, -0.016), (0.072, 0.016), (0.055, 0.022)])
            hub = len(steel.points)
            steel.turned((0, 0, 0), [(0, -0.018), (0.056, -0.018), (0.056, 0.018), (0, 0.018)])
            for shape, first in ((rubber, start), (steel, hub)):  # lay the axle along y
                for k in range(first, len(shape.points)):
                    a, b, c = shape.points[k]
                    shape.points[k] = (x + a, y - c, 0.077 + b)
                    a, b, c = shape.normals[k]
                    shape.normals[k] = (a, -c, b)
    for shape, name in ((cover, "look_cover"), (rubber, "look_rubber"), (steel, "look_frame")):
        shape.into(root, base, name)
    return {"chassis"}


def screw(shape, axis, side, at, across, z, radius=0.0055, sides=10):
    """The flat head of a screw, half a millimeter in front of a board."""
    ring = []
    for k in range(sides):
        a = 2 * math.pi * k / sides * side * (1 if axis == 0 else -1)
        point = [0, 0, z + radius * math.sin(a)]
        point[axis], point[1 - axis] = side * (at + 0.0005), across + radius * math.cos(a)
        ring.append(tuple(point))
    shape.face(ring)


def add_lamps(root, world, door):
    """Two beams beside the hall, each on two masts and with three lamps. They are the only source of light. MuJoCo does not compute the
    light that floor and walls throw back, so a faint even light stands in for it."""
    for light in world.findall("light"):
        world.remove(light)
    ET.SubElement(root.find("visual"), "headlight", active="0", ambient="0 0 0", diffuse="0 0 0", specular="0 0 0")
    steel, glass = Shape("gray steel"), Shape("glow")
    x, top = door[0], LAMP_Z + 0.3
    for y in LAMP_Y:
        for mast in MASTS:
            steel.box((x + mast, y, top / 2), (0.05, 0.05, top / 2), 0.006)
        steel.box((x + sum(MASTS) / 2, y, top), ((MASTS[1] - MASTS[0]) / 2 + 0.05, 0.03, 0.04), 0.005)
        for along in LAMPS:
            at = (x + along, y, LAMP_Z)
            steel.turned(at, [(0.2, 0), (0.17, 0.05), (0.06, 0.12), (0.05, 0.2), (0.012, 0.22), (0.012, 0.28)])
            steel.turned(at, [(0.05, 0.11), (0.165, 0.045), (0.2, 0)])
            glass.turned(at, [(0, -0.07), (0.04, -0.06), (0.07, -0.03), (0.08, 0.01), (0.06, 0.06), (0.05, 0.1)])
            ET.SubElement(world, "light", name=f"lamp{y}{along}", type="spot", pos=text((x + along, y, LAMP_Z + 0.02)), dir=f"0 {0.7 if y < 2 else -0.7} -1", cutoff="75", exponent="1",
                          softness=".6", diffuse=".6 .57 .51", specular=".12 .12 .1", ambient=".07 .07 .068", intensity=LAMP_CD, bulbradius=".1", range="14")
    steel.into(root, world, "look_mast")
    glass.into(root, world, "look_glass")
    for geom in world.findall("geom"):
        if geom.get("mesh") in ("look_mast", "look_glass"):
            geom.set("castshadow", "false")
    ET.SubElement(root.find("asset"), "texture", name="thrown back", type="cube", builtin="gradient", rgb1=".75 .72 .68", rgb2=".5 .48 .46", width="64", height="384")
    ET.SubElement(world, "light", name="thrown back", type="image", texture="thrown back", intensity=BACK, diffuse="0 0 0", specular="0 0 0", castshadow="false")
    ET.SubElement(ET.SubElement(root, "custom"), "numeric", name="filament.cg.exposure", data=EXPOSURE)

"""Dresses the level as a hobby room: a model railway on a wooden table, with a window with a photo behind it, a shelf, a chair, and tools. Only pictures use it.

dress() builds the bodies and joints of env/scene.py once more, throws away every shape that only contact needs, and hangs the seen
shapes onto the same bodies. Nothing in the dressed model has contact, and nobody steps it. Nothing follows the artwork of the game.
"""

import math
import os
from pathlib import Path

import mujoco
import numpy as np

from env import layout as lay
from env import scene
from env.shape import lines, rails
from look.get_assets import PLACE, wanted
from look.props import Prop
from look.shapes import Shape

LIGHT = os.environ.get("G2S_LIGHT") == "1"  # a quick look with little memory: the robot in its contact shapes, and only the small things
MOST = int(os.environ.get("G2S_PICTURE", "1024"))  # pixels along the side of the picture of a surface. Smaller needs less memory
SUN, SKY, FILL = (float(v) for v in os.environ.get("G2S_SUN", "1,1,1").split(","))  # how strong each light is, compared with the numbers below
FLOOR, TABLE = scene.FLOOR, scene.TABLE
ROOM = (-1.75, 2.3, -2.1, 1.80, 1.75)  # the walls, and the ceiling
WINDOW = (-0.45, 1.05, 0.12, 1.42)  # x and z of the hole in the wall on the left of the robot
EXPOSURE = 9.5
# color, metallic, roughness
PLAIN = {"steel": ((0.55, 0.54, 0.52, 1), 1.0, 0.30), "dull steel": ((0.36, 0.36, 0.37, 1), 1.0, 0.48), "brass": ((0.66, 0.47, 0.19, 1), 1.0, 0.34), "black": ((0.020, 0.020, 0.022, 1), 0.0, 0.45),
         "sleeper": ((0.085, 0.050, 0.030, 1), 0.0, 0.85), "cream": ((0.74, 0.66, 0.48, 1), 0.0, 0.60), "roof": ((0.36, 0.075, 0.045, 1), 0.0, 0.62), "pane": ((0.035, 0.055, 0.075, 1), 0.0, 0.10),
         "white": ((0.78, 0.77, 0.73, 1), 0.0, 0.50), "green": ((0.018, 0.115, 0.055, 1), 0.0, 0.26), "red": ((0.50, 0.028, 0.018, 1), 0.0, 0.34), "stone": ((0.40, 0.38, 0.34, 1), 0.0, 0.90),
         "car 1": ((0.52, 0.030, 0.020, 1), 0.0, 0.30), "car 2": ((0.030, 0.130, 0.380, 1), 0.0, 0.30), "car 3": ((0.700, 0.400, 0.030, 1), 0.0, 0.30), "car roof": ((0.20, 0.20, 0.195, 1), 0.0, 0.90),
         "water": ((0.020, 0.085, 0.105, 1), 0.0, 0.05), "pine": ((0.030, 0.090, 0.032, 1), 0.0, 0.95), "leaves": ((0.095, 0.170, 0.035, 1), 0.0, 0.95), "autumn": ((0.300, 0.130, 0.025, 1), 0.0, 0.95),
         "bark": ((0.110, 0.070, 0.042, 1), 0.0, 0.95), "ceiling": ((0.70, 0.68, 0.63, 1), 0.0, 0.95), "camera": ((0.030, 0.031, 0.034, 1), 0.0, 0.42), "camera glass": ((0.008, 0.008, 0.011, 1), 0.0, 0.08), "lens": ((0.020, 0.016, 0.060, 1), 0.0, 0.03),
         "card": ((0.44, 0.31, 0.19, 1), 0.0, 0.90), "box blue": ((0.060, 0.130, 0.220, 1), 0.0, 0.70)}
SURFACE = {"table": ("table", (0.80, 0.72, 0.62, 1)), "parquet": ("floor", (0.78, 0.74, 0.70, 1)), "wall": ("wall", (1, 1, 1, 1)), "grass": ("grass", (0.92, 1.00, 0.72, 1)),
           "gravel": ("gravel", (1, 1, 1, 1)), "oak": ("oak", (1.00, 0.92, 0.80, 1)), "dark oak": ("oak", (0.42, 0.32, 0.24, 1))}  # the scan and a tint
GRAVEL_GRAY = (1.45, 1.38, 1.28)  # the scan is nearly black, and ballast is gray
SMALLER = {"table": 0.4}  # the scan is repeated more often than its real size asks for, so that its grain is fine also for the camera beside the hand
WALL_GRAY = 0.70  # how much of its yellow the wall loses


def materials(spec):
    from PIL import Image

    roles, spaces, wide = mujoco.mjtTextureRole, mujoco.mjtColorSpace, {}
    about = wanted()["surfaces"]
    kinds = {"color": (roles.mjTEXROLE_RGB, spaces.mjCOLORSPACE_SRGB), "normal": (roles.mjTEXROLE_NORMAL, spaces.mjCOLORSPACE_LINEAR), "arm": (roles.mjTEXROLE_ORM, spaces.mjCOLORSPACE_LINEAR)}
    loaded = set()
    for name, (scan, tint) in SURFACE.items():
        wide[name] = about[scan]["wide_m"] * SMALLER.get(name, 1.0)
        material = spec.add_material(name=name, rgba=tint, roughness=1.0, metallic=1.0)
        for kind, (role, space) in kinds.items():
            texture = f"{scan} {kind}"
            if texture not in loaded:
                loaded.add(texture)
                picture = Image.open(PLACE / "surfaces" / f"{scan}_{kind}.jpg").convert("RGB")
                if max(picture.size) > MOST:
                    picture = picture.resize((MOST, MOST), Image.LANCZOS)
                picture = np.asarray(picture, np.float32)
                if texture == "gravel color":
                    picture = 24 + picture * np.array(GRAVEL_GRAY, np.float32)
                if texture == "table color":  # the scan is a dark table in a dark room
                    picture = 1.55 * (0.25 * picture + 0.75 * picture.mean(axis=2, keepdims=True) * np.array((1.13, 0.98, 0.82), np.float32)) + 14
                if texture == "table arm":
                    picture[..., 1] = 135 + 0.45 * picture[..., 1]  # an old table, and not a polished one
                if texture == "wall color":
                    gray = picture.mean(axis=2, keepdims=True)
                    picture = (1 - WALL_GRAY) * picture + WALL_GRAY * gray
                    picture = 178 * np.array((1.03, 1.0, 0.91), np.float32) + 0.75 * (picture - picture.mean(axis=(0, 1)))  # painted once more, so that the spots are faint
                added = spec.add_texture(name=texture, type=mujoco.mjtTexture.mjTEXTURE_2D, colorspace=space, width=picture.shape[1], height=picture.shape[0], nchannel=3)
                added.data = np.clip(picture, 0, 255).astype(np.uint8).tobytes()
            material.textures[int(role)] = texture
    for name, (rgba, metallic, roughness) in PLAIN.items():
        spec.add_material(name=name, rgba=rgba, metallic=metallic, roughness=roughness)
    return wide


def light(spec):
    """The sun through the window, the sky through the window, and what the walls throw back."""
    for old in list(spec.lights):
        spec.delete(old)
    add, kinds = spec.worldbody.add_light, mujoco.mjtLightType
    sun, at = np.array([1.05, 4.2, 2.05]), np.array([0.42, -0.02, 0.0])
    add(name="sun", type=kinds.mjLIGHT_SPOT, pos=sun, dir=at - sun, diffuse=[1.0, 0.90, 0.74], intensity=16100.0 * SUN, cutoff=17, exponent=1, castshadow=True, bulbradius=0.02, range=9)
    sky = np.array([0.30, ROOM[3] - 0.05, 1.10])
    add(name="sky", type=kinds.mjLIGHT_SPOT, pos=sky, dir=np.array([0.35, -0.2, -0.1]) - sky, diffuse=[0.80, 0.90, 1.0], intensity=120.0 * SKY, cutoff=75, exponent=1, castshadow=True, bulbradius=0.25, range=7)
    add(name="ceiling lamp", type=kinds.mjLIGHT_SPOT, pos=[0.75, -0.75, ROOM[4] - 0.08], dir=[-0.22, 0.38, -1], diffuse=[1.0, 0.90, 0.76], intensity=150.0 * FILL, cutoff=75, exponent=1, castshadow=True, bulbradius=0.10, range=7)
    cube = spec.add_texture(name="air", type=mujoco.mjtTexture.mjTEXTURE_2D)
    cube.file, cube.content_type = str(Path(mujoco.__file__).parent / "assets" / "ibl.ktx"), "image/ktx"
    add(name="air", type=kinds.mjLIGHT_IMAGE, texture="air", diffuse=[1.0, 0.96, 0.90], intensity=125.0 * FILL)
    spec.add_text(name="filament.cg.tone_mapping", data=os.environ.get("G2S_TONE", "pbr_neutral"))
    for name, value in {"filament.ao.enabled": 1, "filament.cg.exposure": EXPOSURE, "filament.vignette.enabled": 0}.items():
        spec.add_numeric(name=name, data=[value], size=1)


# pictures with words

def font(size):
    from PIL import ImageFont

    return ImageFont.load_default(size=max(6, round(size)))


def written(spec, name, wide, high, draw, rough=0.6, glow=0.0, dots=600):
    """The material of a printed plate. `draw` gets a pen and the size in pixels."""
    from PIL import Image, ImageDraw

    size = (max(8, round(wide * dots / max(wide, high))), max(8, round(high * dots / max(wide, high))))
    picture = Image.new("RGB", size, (232, 228, 214))
    draw(ImageDraw.Draw(picture), size)
    printed(spec, name, picture, rough, glow)


def printed(spec, name, picture, rough=0.6, glow=0.0):
    size = picture.size
    texture = spec.add_texture(name=name, type=mujoco.mjtTexture.mjTEXTURE_2D, colorspace=mujoco.mjtColorSpace.mjCOLORSPACE_SRGB, width=size[0], height=size[1], nchannel=3)
    texture.data = np.asarray(picture).tobytes()
    material = spec.add_material(name=name, metallic=0.0, roughness=rough, emission=glow)
    material.textures[int(mujoco.mjtTextureRole.mjTEXROLE_RGB)] = name


def plate(body, spec, name, material, corners):
    """Shows a printed picture on four corners: lower left, lower right, upper right, upper left."""
    mesh = spec.add_mesh(name=name)
    mesh.inertia = mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL
    corners = [np.asarray(p, float) for p in corners]
    flat = np.cross(corners[1] - corners[0], corners[3] - corners[0])
    flat /= np.linalg.norm(flat)
    low = [p - 0.0003 * flat for p in corners]
    mesh.uservert, mesh.usernormal = np.ravel(corners + low), np.ravel([flat] * 4 + [-flat] * 4)
    mesh.usertexcoord = np.ravel([(0, 1), (1, 1), (1, 0), (0, 0)] * 2)
    mesh.userface = mesh.userfacenormal = mesh.userfacetexcoord = np.ravel([(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)])
    body.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_MESH, meshname=name, material=material, contype=0, conaffinity=0, mass=0)


def number(k):
    def draw(pen, size):
        w, h = size
        pen.rectangle((0, 0, w, h), fill=(196, 194, 186))  # gray, because the sun falls on it
        pen.rectangle((0.04 * w, 0.04 * h, 0.96 * w, 0.96 * h), outline=(25, 25, 28), width=max(2, round(0.05 * h)))
        pen.text((w / 2, h / 2), str(k), font=font(0.88 * h), fill=(20, 20, 24), anchor="mm", stroke_width=round(0.02 * h), stroke_fill=(20, 20, 24))

    return draw


def order_sign(pen, size):
    w, h = size
    pen.rectangle((0, 0, w, h), fill=(24, 44, 58))
    pen.rectangle((0.015 * w, 0.06 * h, 0.985 * w, 0.94 * h), outline=(232, 226, 205), width=3)
    pen.text((w / 2, h / 2), "1  -  2  -  3", font=font(0.66 * h), fill=(240, 234, 214), anchor="mm")


def poster(pen, size):
    """A drawing of lines and stations, as it hangs in a booking hall. Ours, and of no real place."""
    w, h = size
    pen.rectangle((0, 0, w, h), fill=(236, 226, 200))
    pen.rectangle((0.04 * w, 0.03 * h, 0.96 * w, 0.97 * h), outline=(60, 48, 36), width=4)
    pen.text((w / 2, 0.11 * h), "BRANCH LINES", font=font(0.085 * h), fill=(60, 30, 24), anchor="mm")
    ways = [((170, 44, 34), [(0.12, 0.30), (0.38, 0.30), (0.52, 0.44), (0.52, 0.66), (0.66, 0.80), (0.88, 0.80)]), ((32, 76, 120), [(0.12, 0.72), (0.30, 0.72), (0.52, 0.50), (0.72, 0.30), (0.88, 0.30)]), ((52, 104, 58), [(0.22, 0.88), (0.22, 0.44), (0.36, 0.30)])]
    for color, points in ways:
        points = [(x * w, y * h) for x, y in points]
        pen.line(points, fill=color, width=round(0.022 * w), joint="curve")
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            for t in (0.0, 0.5, 1.0):
                x, y, r = ax + t * (bx - ax), ay + t * (by - ay), 0.016 * w
                pen.ellipse((x - r, y - r, x + r, y + r), fill=(245, 240, 225), outline=(40, 36, 32), width=3)


def outdoors():
    """What one sees through the window: a third of a photo that goes all around, a little out of focus, with the horizon at 30% of its height."""
    from PIL import Image, ImageEnhance, ImageFilter

    photo = Image.open(PLACE / "surfaces" / "window_color.jpg")
    photo.draft("RGB", (4096, 2048))  # half its size is enough, and takes a quarter of the memory
    (w, h), high = photo.size, 0.2 * photo.size[0]
    top = round(0.5 * h - 0.70 * high)
    photo = photo.crop((0, top, w // 3, top + round(high))).convert("RGB").filter(ImageFilter.GaussianBlur(w / 3000))
    photo = ImageEnhance.Color(ImageEnhance.Contrast(photo).enhance(1.15)).enhance(1.25)  # the bright window takes some of both away again
    return Image.merge("RGB", [band.point(lambda v, much=much: round(v * much)) for band, much in zip(photo.split(), (0.88, 1.0, 1.0))])  # the light of the room is yellow


# small shapes

def blob(shape, middle, r, dice, flat=0.85):
    """A lump of foliage, or a stone."""
    rings, sides = (6, 9) if r < 0.005 else (9, 14)
    points, ways = [], []
    for i in range(rings + 1):
        a = math.pi * i / rings
        ring, out = [], []
        for j in range(sides):
            far = r * dice.uniform(0.86, 1.10) if 0 < i < rings else r
            b = 2 * math.pi * j / sides
            way = np.array([math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), flat * math.cos(a)])
            ring.append(np.asarray(middle, float) + far * way)
            way = way + dice.normal(0, 0.22, 3)  # leaves look into all directions
            out.append(way / np.linalg.norm(way))
        points.append(ring)
        ways.append(out)
    for i in range(rings):
        for j in range(sides):
            k = (j + 1) % sides
            corners = [(i + 1, j), (i + 1, k), (i, k), (i, j)]
            for three in ((0, 2, 3), (0, 1, 2)):
                if (i == 0 and three == (0, 2, 3)) or (i == rings - 1 and three == (0, 1, 2)):
                    continue
                shape.face([points[m][n] for m, n in (corners[q] for q in three)], [ways[m][n] for m, n in (corners[q] for q in three)])


def tree(shapes, x, y, z, high, dice):
    if dice.random() < 0.45:  # a conifer
        shapes["bark"].turned((x, y, z), [(0.0022, 0), (0.0016, 0.3 * high)], sides=8)
        r, outline = 0.24 * high, []
        for k in range(5):
            low = (0.16 + 0.17 * k) * high
            outline += [(r * (1 - 0.19 * k), low), (r * (0.42 - 0.085 * k), low + 0.15 * high)]
        shapes["pine"].turned((x, y, z), [(0, 0.16 * high), *outline, (0, high)], sides=11, flutes=7, deep=0.22)
    else:
        shapes["bark"].turned((x, y, z), [(0.0026, 0), (0.0018, 0.25 * high), (0.0014, 0.6 * high)], sides=8)
        kind = shapes["autumn" if dice.random() < 0.25 else "leaves"]
        for _ in range(5):
            r = high * dice.uniform(0.16, 0.24)
            blob(kind, (x + dice.uniform(-0.15, 0.15) * high, y + dice.uniform(-0.15, 0.15) * high, z + high * dice.uniform(0.52, 0.80)), r, dice)


def bush(shapes, x, y, z, r, dice):
    blob(shapes["leaves" if dice.random() < 0.7 else "pine"], (x, y, z + 0.45 * r), r, dice, 0.7)


def track_shapes(shapes, piece, slab="oak"):
    """A piece of track around its own middle, with its underside at 0: a wooden slab with grass, a bed of gravel, sleepers, and rails."""
    a, b, c = lay.TILE
    top = 2 * c
    shapes[slab].block((0, 0, c - 0.0004), (a, b, c - 0.0004), soft=0.0006)
    shapes["grass"].block((0, 0, top - 0.0005), (a - 0.0007, b - 0.0007, 0.0005), soft=0.0003)
    for n, (at, far) in enumerate(lines(piece)):
        half, high, steps = 0.0145, top + 0.0005 + 0.0001 * n, 14
        begin = lay.PITCH / 2 - a + 0.0008
        spots = [at(begin + (far - 2 * begin) * k / steps) for k in range(steps + 1)]
        edge = [((x - w * math.sin(t), y + w * math.cos(t)), (x + w * math.sin(t), y - w * math.cos(t))) for (x, y, t), w in ((s, half) for s in spots)]
        for (l0, r0), (l1, r1) in zip(edge, edge[1:]):
            shapes["gravel"].face([(*r0, high), (*r1, high), (*l1, high), (*l0, high)])
        count = round(far / 0.0076)
        for k in range(count):
            x, y, t = at(begin + (far - 2 * begin) * (k + 0.5) / count)
            shapes["sleeper"].block((x, y, top + 0.0009 + 0.0001 * n), (0.0015, 0.0125, 0.0007), soft=0.0002, turn=t)
    for x, y, t, far in rails(piece):
        shapes["steel"].block((x, y, top + lay.RAIL[1] / 2), (far, lay.RAIL[0], lay.RAIL[1] / 2), soft=0.0003, turn=t)


def house_shapes(shapes, piece):
    """The small house by which the robot holds a piece. Its walls are where the contact shape is."""
    (x, y), (a, b, c), z = lay.HOUSES[piece], lay.HOUSE, 2 * lay.TILE[2]
    eaves = z + 1.45 * c
    shapes["cream"].block((x, y, (z + eaves) / 2), (a, b, (eaves - z) / 2), soft=0.0005)
    ridge, r = z + 2 * c, shapes["roof"]
    p = [(x - a, y - b, eaves), (x + a, y - b, eaves), (x + a, y + b, eaves), (x - a, y + b, eaves), (x - 0.5 * a, y, ridge), (x + 0.5 * a, y, ridge)]
    for face in ((0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)):
        r.face([p[i] for i in face])
    for s in (-1, 1):
        for t in (-0.45, 0.45):
            shapes["pane"].block((x + t * a, y + s * b, z + 0.0075), (0.0017, 0.00025, 0.0022), soft=0.0001)
            shapes["pane"].block((x + s * a, y + t * b, z + 0.0075), (0.00025, 0.0017, 0.0022), soft=0.0001)


def car_shapes(shapes, k):
    a, b, c = lay.CAR
    up = lay.CAR_UP + c
    body = shapes[f"car {k}"]
    body.block((0, 0, -0.0012), (a, b, c - 0.0012), soft=0.0012)
    shapes["car roof"].block((0, 0, c - 0.0014), (a, b - 0.0004, 0.0014), soft=0.0010)
    for s in (-1, 1):
        for x in (-0.0195, 0.0195):
            shapes["pane"].block((x, s * b, 0.0015), (0.0042, 0.0003, 0.0036), soft=0.0001)
        shapes["cream"].block((0, s * b, -0.0062), (a - 0.0012, 0.0002, 0.0005), soft=0.0001)
        shapes["black"].block((s * (a - 0.0005), 0, -0.0065), (0.0008, 0.0030, 0.0016), soft=0.0003)
        shapes["black"].block((s * lay.BOGIE, 0, -up + 0.0055), (0.0080, 0.0068, 0.0010), soft=0.0004)  # the sockets of the balls
        for y in (-1, 1):
            shapes["black"].block((s * lay.BOGIE, y * 0.0071, -up + 0.0042), (0.0080, 0.0005, 0.0022), soft=0.0002)


def engine_shapes(shapes, x, y, z):
    """A tank engine that looks away from the cars. It fills the box that stands for it in the trial."""
    a, b, high = scene.ENGINE[0], scene.ENGINE[1], 2 * scene.ENGINE[2]
    green, black, brass = shapes["green"], shapes["black"], shapes["brass"]
    at = lambda u, v, w: (x + v, y - u, z + w)  # u runs toward the front
    black.block(at(0, 0, 0.0045), (b, a, 0.0015), soft=0.0005)
    shapes["red"].block(at(a - 0.001, 0, 0.0045), (b, 0.0010, 0.0020), soft=0.0003)
    shapes["red"].block(at(-a + 0.001, 0, 0.0045), (b, 0.0010, 0.0020), soft=0.0003)
    green.tube([at(-0.012, 0, 0.0140), at(0.033, 0, 0.0140)], 0.0068, 22)
    black.tube([at(0.032, 0, 0.0140), at(0.036, 0, 0.0140)], 0.0071, 22)
    for u in (-0.002, 0.010, 0.022):
        brass.tube([at(u, 0, 0.0140), at(u + 0.0008, 0, 0.0140)], 0.0070, 22)
    for v in (-1, 1):
        green.block(at(0.008, v * 0.0088, 0.0105), (0.0022, 0.017, 0.0050), soft=0.0006)
        for u in (-0.030, -0.014, 0.002, 0.018):
            shapes["red"].tube([at(u, v * 0.0094, 0.0018), at(u, v * 0.0104, 0.0018)], 0.0055, 18)
            shapes["steel"].tube([at(u, v * 0.0103, 0.0018), at(u, v * 0.0107, 0.0018)], 0.0017, 10)
        shapes["steel"].block(at(-0.006, v * 0.0110, 0.0005), (0.0004, 0.025, 0.0007), soft=0.0001)
        green.block(at(-0.026, v * 0.0104, 0.0140), (0.0008, 0.0135, 0.0085), soft=0.0003)
        shapes["pane"].block(at(-0.024, v * 0.0111, 0.0180), (0.0003, 0.0045, 0.0030), soft=0.0001)
    green.block(at(-0.0130, 0, 0.0140), (0.0100, 0.0008, 0.0085), soft=0.0003)
    green.block(at(-0.0385, 0, 0.0110), (0.0100, 0.0008, 0.0055), soft=0.0003)
    black.block(at(-0.026, 0, 0.0233), (b, 0.0155, 0.0010), soft=0.0006)
    black.turned(at(0.028, 0, 0.0195), [(0.0028, 0), (0.0022, 0.002), (0.0022, 0.0066), (0.0031, 0.0072), (0.0031, 0.0085), (0.0018, 0.0085), (0, 0.0060)], sides=18)
    brass.turned(at(0.008, 0, 0.0200), [(0.0034, 0), (0.0032, 0.0025), (0.0020, 0.0042), (0, 0.0048)], sides=18)


def station_shapes(shapes, plan, dice):
    """The track in the station, its platform, and the station house beside it on the side where the board has room. Returns where its sign hangs."""
    (x0, y0), p = lay.CORNER, lay.PITCH
    x, edge = lay.cell_at(0, plan["exit_row"])[0], y0 - lay.COLUMNS * p
    begin, end = edge - 0.002, edge - lay.ENGINE_FRONT - 2 * scene.ENGINE[0] - 0.012
    shapes["oak"].block((x, (begin + end) / 2, (lay.BED + lay.TOP) / 2 - 0.0004), (0.038, (begin - end) / 2, (lay.TOP - lay.BED) / 2 - 0.0004), soft=0.0006)
    shapes["gravel"].block((x, (begin + end) / 2, lay.TOP - 0.0002), (0.0370, (begin - end) / 2 - 0.0008, 0.0006), soft=0.0002)
    for k in range(int((begin - end) / 0.0076)):
        shapes["sleeper"].block((x, begin - 0.004 - 0.0076 * k, lay.TOP + 0.0009), (0.0125, 0.0015, 0.0007), soft=0.0002)
    for s in (-1, 1):
        shapes["steel"].block((x + s * (lay.GAUGE / 2 + lay.RAIL[0]), (end + begin - 0.006) / 2, lay.TOP + lay.RAIL[1] / 2), (lay.RAIL[0], (begin - 0.006 - end) / 2, lay.RAIL[1] / 2), soft=0.0003)
        shapes["steel"].block((x + s * (lay.GAUGE / 2 + lay.RAIL[0] + 0.0005), begin - 0.003, lay.TOP + lay.RAIL[1] / 2), (0.0032, lay.RAIL[0], lay.RAIL[1] / 2), soft=0.0003, turn=math.pi / 2 + s * -0.17)
    engine_shapes(shapes, x, edge - lay.ENGINE_FRONT - scene.ENGINE[0], lay.TOP + 0.004)
    side = 1 if plan["exit_row"] < 2 else -1
    px, py = x + side * 0.0555, edge - 0.175
    shapes["stone"].block((px, py, lay.BED + 0.0065), (0.0165, 0.110, 0.0065), soft=0.0008)
    shapes["white"].block((px - side * 0.0150, py, lay.BED + 0.0132), (0.0012, 0.108, 0.0003), soft=0.0001)
    hx, hy, z = x + side * 0.101, py, lay.BED
    a, b, high = 0.028, 0.056, 0.036
    shapes["cream"].block((hx, hy, z + high / 2), (a, b, high / 2), soft=0.0008)
    shapes["stone"].block((hx, hy, z + 0.003), (a + 0.0008, b + 0.0008, 0.003), soft=0.0006)
    over, rise = 0.005, 0.020
    q = [(hx - a - over, hy - b - over, z + high), (hx + a + over, hy - b - over, z + high), (hx + a + over, hy + b + over, z + high), (hx - a - over, hy + b + over, z + high), (hx, hy - 0.72 * b, z + high + rise), (hx, hy + 0.72 * b, z + high + rise)]
    for face in ((1, 2, 5, 4), (3, 0, 4, 5), (0, 1, 4), (2, 3, 5), (3, 2, 1, 0)):
        shapes["roof"].face([q[i] for i in face])
    shapes["cream"].block((hx, hy - 0.030, z + high + 0.016), (0.0045, 0.0045, 0.012), soft=0.0005)
    for s in (-1, 1):
        for v in (-0.040, -0.020, 0.020, 0.040):
            shapes["white"].block((hx + s * a, hy + v, z + 0.019), (0.0006, 0.0056, 0.0078), soft=0.0002)
            shapes["pane"].block((hx + s * a, hy + v, z + 0.019), (0.0009, 0.0046, 0.0068), soft=0.0001)
        shapes["green"].block((hx + s * a, hy, z + 0.013), (0.0008, 0.0060, 0.0120), soft=0.0002)
    for _ in range(70 if not LIGHT else 40):  # trees where no car and no hand goes
        u, v = dice.uniform(scene.BOARD[0] + 0.02, scene.BOARD[1] - 0.02), dice.uniform(scene.BOARD[2] + 0.02, edge - 0.07)
        near_lever = abs(u - lay.LEVER[0]) < 0.075 and v > lay.LEVER[1] - 0.12
        if abs(u - x) > 0.052 and not (abs(u - hx) < 0.050 and abs(v - hy) < 0.080) and not (abs(u - px) < 0.03 and abs(v - py) < 0.13) and not near_lever:
            high = dice.uniform(0.030, 0.055) if u < x else dice.uniform(0.018, 0.030)  # low ones in front of the train
            tree(shapes, u, v, lay.BED + 0.001, min(high, 0.038) if v > edge - 0.17 else high, dice)  # and beside the cells, where the hand works
    return hx - side * (a + 0.0012), hy, z + 0.0325, side


def board_shapes(shapes, plan, dice):
    (x0, y0), p = lay.CORNER, lay.PITCH
    a, b, c, d = scene.BOARD
    x0, wide, long = x0 + plan["rows"][0] * p, (plan["rows"][1] - plan["rows"][0]) * p, lay.COLUMNS * p
    soft = 0.0015
    shapes["dark oak"].block(((a + b) / 2, (c + d) / 2, lay.BED / 2 - 0.0005), ((b - a) / 2, (d - c) / 2, lay.BED / 2 - 0.0005), soft=soft)
    for lo, hi in (((a + 0.004, c + 0.004), (b - 0.004, y0 - long - 0.002)), ((a + 0.004, y0 - long - 0.002), (x0 - 0.002, d - 0.004)), ((x0 + wide + 0.002, y0 - long - 0.002), (b - 0.004, d - 0.004)), ((x0 - 0.002, y0 + 0.002), (x0 + wide + 0.002, d - 0.004))):
        shapes["grass"].block(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lay.BED - 0.0006), ((hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, 0.0006), soft=0.0002)
    shapes["oak"].block((x0 + wide / 2, y0 - long / 2, lay.BED - 0.0006), (wide / 2 + 0.002, long / 2 + 0.002, 0.00055), soft=0.0002)
    half, high = scene.BEAD
    for k in range(plan["rows"][1] - plan["rows"][0] + 1):
        shapes["dark oak"].block((x0 + k * p, y0 - long / 2, lay.BED + high), (half, long / 2 + half, high), soft=0.0003)
    for k in range(lay.COLUMNS + 1):
        for r in range(plan["rows"][1] - plan["rows"][0]):
            shapes["dark oak"].block((x0 + (r + 0.5) * p, y0 - k * p, lay.BED + high), (p / 2 - half, half, high), soft=0.0003)
    for _ in range(60):  # low bushes around the cells. The hand passes above them
        u, v = dice.uniform(a + 0.012, b - 0.012), dice.uniform(y0 - long - 0.03, d - 0.010)
        r = dice.uniform(0.003, 0.0075)
        inside = x0 - r - 0.006 < u < x0 + wide + r + 0.006 and y0 - long - 0.06 < v < y0 + r + 0.004
        if not inside and math.dist((u, v), lay.LEVER) > 0.09:
            bush(shapes, u, v, lay.BED, r, dice)
    for cell in plan["rocks"]:  # a pond that no track crosses
        x, y = lay.cell_at(*cell)
        shapes["oak"].block((x, y, lay.BED + 0.0034), (lay.TILE[0], lay.TILE[1], 0.0034), soft=0.0006)
        shapes["grass"].block((x, y, lay.TOP - 0.0009), (lay.TILE[0] - 0.0007, lay.TILE[1] - 0.0007, 0.0006), soft=0.0003)
        rim = [(x + (0.027 + 0.004 * math.sin(3 * t + cell[0])) * math.cos(t), y + (0.025 + 0.004 * math.cos(2 * t + cell[1])) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 29)[:-1]]
        shapes["water"].face([(*q, lay.TOP - 0.0001) for q in rim])
        for q in rim[::2]:
            blob(shapes["stone"], (*q, lay.TOP - 0.0002), dice.uniform(0.0018, 0.0032), dice, 0.6)
        for _ in range(4):
            q = rim[dice.integers(len(rim))]
            bush(shapes, x + 1.18 * (q[0] - x), y + 1.18 * (q[1] - y), lay.TOP, dice.uniform(0.003, 0.005), dice)
    for start in plan["starts"]:  # the end of the line behind each car
        x, y, turn = lay.start_at(start)
        back = lay.TILE[0] - 0.003
        at = (x - back * math.cos(turn), y - back * math.sin(turn))
        shapes["red"].block((*at, lay.TOP + 0.0110), (0.0020, 0.0100, 0.0024), soft=0.0006, turn=turn)
        for s in (-1, 1):
            shapes["dull steel"].block((at[0] - s * 0.0070 * math.sin(turn), at[1] + s * 0.0070 * math.cos(turn), lay.TOP + 0.0050), (0.0016, 0.0012, 0.0050), soft=0.0003, turn=turn)
    a, b, c, d = scene.TRAY
    shapes["oak"].block(((a + b) / 2, (c + d) / 2, lay.BED / 2), ((b - a) / 2, (d - c) / 2, lay.BED / 2), soft=0.0015, shift=(0.3, 0.2))
    x, y = lay.LEVER
    shapes["dull steel"].block((x, y, lay.BED + 0.007), (0.022, 0.022, 0.007), soft=0.0015)
    shapes["stone"].block((x, y, lay.BED + 0.0005), (0.027, 0.027, 0.0008), soft=0.0004)
    for s in (-1, 1):
        shapes["steel"].block((x, y + s * 0.0065, scene.LEVER_UP - 0.001), (0.007, 0.0018, 0.0060), soft=0.0006)


def lever_shapes(shapes):
    long = scene.LEVER_LONG
    shapes["steel"].block((0, 0, long / 2 - 0.010), (0.003, 0.003, long / 2 - 0.010), soft=0.0008)
    shapes["red"].block((0, 0, long - 0.012), (0.007, 0.010, 0.012), soft=0.0020)


def camera_shapes(shapes, middle, half):
    """The camera beside the hand. It fills the box that stands for it in the trial, and looks the way the fingers point."""
    (x, y, z), (a, b, c) = middle, half
    shapes["camera"].block((x, y, z - 0.0004), (a, b, c - 0.0004), soft=0.0035)
    front, black = z + c - 0.0008, shapes["camera glass"]
    black.block((x, y, front), (a - 0.0040, b - 0.0045, 0.0004), soft=0.0002)
    for v, r in ((-0.030, 0.0045), (0.0, 0.0060), (0.030, 0.0045)):  # two eyes for depth, and between them the one that takes the pictures
        shapes["dull steel"].turned((x, y + v, front + 0.0004), [(r, 0), (r, 0.0004), (r - 0.0009, 0.0004)], sides=28)
        shapes["lens"].turned((x, y + v, front + 0.0004), [(r - 0.0009, 0.0002), (0, 0.0003)], sides=28)
    for v in np.linspace(-0.026, 0.026, 14):  # slots for the heat, on the side that looks away from the hand, and on the back
        black.block((x + a - 0.0002, y + v, z), (0.0003, 0.0010, c - 0.0050), soft=0.0001)
        black.block((x, y + v, z - c + 0.0001), (a - 0.0050, 0.0010, 0.0003), soft=0.0001)
    for v in (-b + 0.0065, b - 0.0065):
        shapes["steel"].block((x + a - 0.0002, y + v, z), (0.0003, 0.0016, 0.0016), soft=0.0002)
        shapes["steel"].block((x, y + v, z - c + 0.0001), (0.0016, 0.0016, 0.0003), soft=0.0002)


def pillar_shapes(shapes, middle, half):
    """What an arm is bolted to: an oak post between two plates of steel. It fills the box that stands for it in the trial."""
    (x, y, z), (a, b, c) = middle, half
    shapes["dark oak"].block((x, y, z), (a - 0.006, b - 0.006, c - 0.008), soft=0.003)
    for s in (-1, 1):
        shapes["dull steel"].block((x, y, z + s * (c - 0.005)), (a, b, 0.005), soft=0.0015)
        for u in (-1, 1):
            for v in (-1, 1):
                shapes["steel"].turned((x + u * (a - 0.014), y + v * (b - 0.014), z + s * (c - 0.005) + 0.005), [(0.006, 0), (0.006, 0.004), (0, 0.004)], sides=6)


def room_shapes(shapes):
    """The table, the walls with the window, and the floor."""
    a, b, c, d, thick = TABLE
    shapes["table"].across = True
    shapes["table"].block(((a + b) / 2, (c + d) / 2, -thick / 2), ((b - a) / 2, (d - c) / 2, thick / 2), soft=0.004)
    for x in (a + 0.07, b - 0.07):
        for y in (c + 0.07, d - 0.07):
            shapes["table"].block((x, y, (FLOOR - thick) / 2), (0.032, 0.032, (-thick - FLOOR) / 2), soft=0.004)
    shapes["table"].block((b - 0.07, (c + d) / 2, -thick - 0.045), (0.011, (d - c) / 2 - 0.10, 0.045), soft=0.003)  # none in front, where a robot on wheels drives under the top
    for y in (c + 0.07, d - 0.07):
        shapes["table"].block(((a + b) / 2, y, -thick - 0.045), ((b - a) / 2 - 0.10, 0.011, 0.045), soft=0.003)
    a, b, c, d, top = ROOM
    shapes["parquet"].face([(a, c, FLOOR), (b, c, FLOOR), (b, d, FLOOR), (a, d, FLOOR)])
    shapes["ceiling"].face([(a, c, top), (a, d, top), (b, d, top), (b, c, top)])
    wall, white = shapes["wall"], shapes["white"]
    wall.face([(b, d, FLOOR), (b, c, FLOOR), (b, c, top), (b, d, top)])
    wall.face([(a, c, FLOOR), (a, d, FLOOR), (a, d, top), (a, c, top)])
    wall.face([(b, c, FLOOR), (a, c, FLOOR), (a, c, top), (b, c, top)])
    p, q, low, high = WINDOW
    for x0, x1, z0, z1 in ((a, p, FLOOR, top), (q, b, FLOOR, top), (p, q, FLOOR, low), (p, q, high, top)):  # thick, so that the sun comes in only through the hole
        wall.block(((x0 + x1) / 2, d + 0.09, (z0 + z1) / 2), ((x1 - x0) / 2, 0.09, (z1 - z0) / 2), soft=0.0001)
    for x in (p - 0.03, q + 0.03):
        white.block((x, d - 0.006, (low + high) / 2), (0.035, 0.012, (high - low) / 2 + 0.03), soft=0.003)
    white.block(((p + q) / 2, d - 0.006, high + 0.035), ((q - p) / 2 + 0.075, 0.014, 0.038), soft=0.003)
    white.block(((p + q) / 2, d - 0.045, low - 0.012), ((q - p) / 2 + 0.085, 0.075, 0.014), soft=0.004)
    for x in (p + 0.02, (p + q) / 2, q - 0.02):
        white.block((x, d + 0.09, (low + high) / 2), (0.020, 0.018, (high - low) / 2), soft=0.003)
    for x in ((3 * p + q) / 4, (p + 3 * q) / 4):
        white.block((x, d + 0.09, (low + high) / 2), (0.009, 0.012, (high - low) / 2), soft=0.002)
    for z in (low + 0.02, low + 0.42 * (high - low), low + 0.72 * (high - low), high - 0.02):
        white.block(((p + q) / 2, d + 0.09, z), ((q - p) / 2, 0.014, 0.012), soft=0.002)
    for x0, y0, x1, y1 in ((b, c, b, d), (a, d, b, d), (a, c, b, c), (a, c, a, d)):  # a skirting board
        white.block(((x0 + x1) / 2, (y0 + y1) / 2, FLOOR + 0.055), (max(abs(x1 - x0) / 2, 0.010), max(abs(y1 - y0) / 2, 0.010), 0.055), soft=0.003)
    x, y = SHELF  # boxes of models in the shelf
    for k, (row, v, kind, w, h) in enumerate(((3, -0.36, "card", 0.11, 0.16), (3, -0.30, "box blue", 0.05, 0.22), (3, 0.34, "car 1", 0.12, 0.10), (2, 0.0, "box blue", 0.13, 0.14), (2, -0.34, "card", 0.12, 0.20), (2, 0.36, "green", 0.10, 0.16), (1, 0.33, "card", 0.13, 0.22), (1, -0.02, "car 3", 0.11, 0.12))):
        shapes[kind].block((x - 0.02, y + v, FLOOR + 0.012 + (0.0, 0.39, 0.785, 1.165)[row] + h / 2), (0.11, w, h / 2), soft=0.003)


# things from Poly Haven: x, y, z, heading, in meters and degrees. Those in NEAR stand on the table
SHELF = (ROOM[0] + 0.20, 0.42)
NEAR = {"potted_plant_04": (0.56, 0.87, 0.0, 20), "alarm_clock_01": (0.17, 0.84, 0.0, 22), "desk_lamp_arm_01": (0.84, 0.80, 0.0, 215), "spray_paint_bottles": (0.36, 0.84, 0.0, 12), "pliers": (0.87, -0.66, 0.0, 64), "screwdrivers_02": (0.84, 0.38, 0.0, 8)}
AROUND = {"wooden_display_shelves_01": (*SHELF, FLOOR, 0), "book_encyclopedia_set_01": (ROOM[0] + 0.17, 0.12, FLOOR + 1.557, 90), "potted_plant_02": (ROOM[0] + 0.45, 1.36, FLOOR, 40), "rubber_duck_toy": (ROOM[0] + 0.22, 0.84, FLOOR + 1.557, 130),
          "standing_picture_frame_01": (ROOM[0] + 0.20, 0.07, FLOOR + 1.166, 0), "GreenChair_01": (-0.80, 1.20, FLOOR, 200)}
LYING = {"pliers": 0.009}  # the file has them upright


def dress(plan):
    """The seen model of a layout, as an MjSpec."""
    spec = scene.build(plan, seen=not LIGHT)
    spec.modelname = "hobby room"
    spec.stat.extent, spec.stat.center = 3.0, [0.3, 0, 0.2]
    spec.visual.map.zfar, spec.visual.map.znear = 12, 0.003
    eye = spec.geom("robot/wrist camera")
    hand, eye = eye.parent, (eye.pos.copy(), eye.size.copy())
    for geom in list(spec.geoms):  # also the contact shapes of the robot
        if geom.classname and "visual" in geom.classname.name or geom.name == "robot/stand" or LIGHT and geom.parent.name.startswith("robot/") and geom.type == mujoco.mjtGeom.mjGEOM_MESH:
            geom.contype = geom.conaffinity = 0
        else:
            spec.delete(geom)
    for geom in spec.geoms:
        geom.group = 2  # the contact shapes of the robot are in a group that nobody draws
    cars = range(1, lay.CARS + 1)
    balls = [f"ball {k} {n}" for k in cars for n in range(len(scene.ROLLERS))]
    for name in ["lever", *(f"car {k}" for k in cars), *balls]:  # the weight is never used, but a body that moves needs one
        body = spec.body(name)
        body.mass, body.inertia, body.explicitinertial = 1.0, [1.0, 1.0, 1.0], True
    wide = materials(spec)
    light(spec)
    pillar = next((geom for geom in spec.geoms if geom.name == "robot/stand"), None)  # a robot on wheels has none
    stand = None if pillar is None else (pillar.pos.copy(), pillar.size.copy())
    if stand:
        spec.delete(pillar)
    dice, kept = np.random.default_rng(plan["exit_row"] % 7 * 100 + len(plan["rocks"])), {}

    def fresh():
        return {name: Shape(wide.get(name, 1.0)) for name in [*SURFACE, *PLAIN]}

    def hang(body, name, make, **at):
        """Shows what `make` adds to its shapes. Several bodies may share the same name, and then the same meshes."""
        if name not in kept:
            shapes, kept[name] = fresh(), []
            make(shapes)
            for material, shape in shapes.items():
                if shape.faces:
                    shape.add_to(spec, f"{name} {material}")
                    kept[name].append(material)
        for k, material in enumerate(kept[name]):
            body.add_geom(type=mujoco.mjtGeom.mjGEOM_MESH, meshname=f"{name} {material}", material=material, contype=0, conaffinity=0, mass=0, **at)

    world, signs = spec.worldbody, []
    hang(world, "room", room_shapes)
    if stand:
        hang(world, "pillar", lambda s: pillar_shapes(s, *stand))
    hang(hand, "camera", lambda s: camera_shapes(s, *eye))
    hang(world, "board", lambda s: board_shapes(s, plan, dice))
    hang(world, "station", lambda s: signs.append(station_shapes(s, plan, dice)))
    for start in plan["starts"]:
        x, y, turn = lay.start_at(start)
        hang(world, "fixed track", lambda s: track_shapes(s, "straight", "dark oak"), pos=[x, y, lay.BED], quat=scene.quat(turn))
    for column, row, piece, turn in plan["fixed"]:
        hang(world, f"fixed {piece}", lambda s: track_shapes(s, piece, "dark oak"), pos=[*lay.cell_at(column, row), lay.BED], quat=scene.quat(lay.heading_of(turn)))
    for k, (piece, *_) in enumerate(plan["tray"]):
        hang(spec.body(f"piece {k}"), piece, lambda s: (track_shapes(s, piece), house_shapes(s, piece)))
    hang(spec.body("lever"), "lever", lever_shapes)
    a, b, c = lay.CAR
    for k in cars:
        car = spec.body(f"car {k}")
        hang(car, f"wagon {k}", lambda s: car_shapes(s, k))
        written(spec, f"number {k}", 0.018, 0.018, number(k), rough=0.90, dots=128)
        plate(car, spec, f"roof {k}", f"number {k}", [(0.0095, -0.0095, c + 0.0003), (0.0095, 0.0095, c + 0.0003), (-0.0095, 0.0095, c + 0.0003), (-0.0095, -0.0095, c + 0.0003)])
        for s in (-1, 1):
            plate(car, spec, f"side {k} {s}", f"number {k}", [(-s * -0.0068, s * (b + 0.0005), -0.0062), (-s * 0.0068, s * (b + 0.0005), -0.0062), (-s * 0.0068, s * (b + 0.0005), 0.0070), (-s * -0.0068, s * (b + 0.0005), 0.0070)])
    for name in balls:
        spec.body(name).add_geom(type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[scene.BALL_R, 0, 0], material="steel", contype=0, conaffinity=0, mass=0)

    written(spec, "order sign", 0.070, 0.0095, order_sign, rough=0.5)
    x, y, z, side = signs[0]
    plate(world, spec, "station sign", "order sign", [(x, y + side * 0.035, z - 0.0048), (x, y - side * 0.035, z - 0.0048), (x, y - side * 0.035, z + 0.0048), (x, y + side * 0.035, z + 0.0048)])
    written(spec, "poster", 0.50, 0.70, poster, rough=0.5, dots=700)
    wall = ROOM[0] + 0.012
    plate(world, spec, "poster on the wall", "poster", [(wall, -0.92, 0.28), (wall, -0.42, 0.28), (wall, -0.42, 0.98), (wall, -0.92, 0.98)])
    printed(spec, "outdoors", outdoors(), rough=1.0, glow=0.0032)
    far = ROOM[3] + 2.9
    plate(world, spec, "view from the window", "outdoors", [(-3.6, far, -0.9), (4.4, far, -0.9), (4.4, far, 3.9), (-3.6, far, 3.9)])

    for name, (x, y, z, turn) in {**NEAR, **({} if LIGHT else AROUND)}.items():
        prop = Prop(name)
        half = math.radians(turn) / 2
        quat, low = [math.cos(half), 0, 0, math.sin(half)], 0.0 if name == "desk_lamp_arm_01" else -prop.low[2]
        if name in LYING:
            quat, low = [v / math.sqrt(2) for v in (math.cos(half), math.cos(half), math.sin(half), math.sin(half))], LYING[name]
        body = world.add_body(name=name, pos=[x, y, z + low], quat=quat)
        for mesh, material in prop.add_to(spec, MOST if name in NEAR else min(MOST, 512)):
            body.add_geom(name=mesh, type=mujoco.mjtGeom.mjGEOM_MESH, meshname=mesh, material=material, contype=0, conaffinity=0, mass=0)
    return spec

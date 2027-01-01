"""Dresses the desk as a checkpoint booth on a winter day. Only pictures use it.

dress() builds the bodies and joints of env/scene.py once more, throws away every shape that only contact needs, and hangs the seen shapes
onto the same bodies. Nothing in the dressed model has contact, and nobody steps it. Nothing follows the artwork of the game.
"""

import math
import os
from pathlib import Path

import mujoco
import numpy as np

from env import layout as lay
from env import scene
from look import printed
from look.get_assets import PLACE, files, wanted
from look.props import parts, picture_of
from look.shapes import Shape

ROLE, SPACE = mujoco.mjtTextureRole, mujoco.mjtColorSpace
ROOM = (-1.35, lay.GLASS_X, -1.15, 1.15, -0.76, 1.55)  # the inside: x, y, and from the floor to the ceiling
WINDOW = (-0.62, 0.62, 0.92)  # its two sides along y, and its upper edge
GROUND = -0.95
TINT = {"wall": (0.80, 0.74, 0.58, 1), "dado": (0.26, 0.38, 0.31, 1), "ceiling": (0.86, 0.84, 0.78, 1), "desk": (1.0, 0.92, 0.80, 1), "floor": (0.75, 0.66, 0.56, 1), "ground": (1, 1, 1, 1),
        "concrete": (0.82, 0.82, 0.80, 1), "metal": (0.55, 0.66, 0.58, 1), "leather": (0.62, 0.78, 0.62, 1), "cover": (0.60, 0.28, 0.22, 1), "snow": (1, 1, 1, 1)}
MADE_OF = {"dado": "wall", "ceiling": "wall", "cover": "leather"}  # the same surface in another shade
# color, metallic, roughness
PLAIN = {"steel": ((0.56, 0.57, 0.58, 1), 1.0, 0.34), "dark steel": ((0.20, 0.21, 0.22, 1), 1.0, 0.45), "tray": ((0.055, 0.058, 0.065, 1), 0.0, 0.60), "black": ((0.02, 0.02, 0.022, 1), 0.0, 0.5), "paper": ((0.78, 0.74, 0.62, 1), 0.0, 0.9),
         "red": ((0.42, 0.02, 0.02, 1), 0.0, 0.32), "green": ((0.02, 0.20, 0.07, 1), 0.0, 0.32), "signal red": ((0.55, 0.03, 0.02, 1), 0.0, 0.5), "signal white": ((0.80, 0.80, 0.78, 1), 0.0, 0.5),
         "brass": ((0.62, 0.44, 0.17, 1), 1.0, 0.35), "glass": ((0.80, 0.92, 0.90, 0.10), 0.0, 0.05), "lit": ((1.0, 0.97, 0.88, 1), 0.0, 0.6)}
SUN, SUN_LUX, SKY_LUX, STOPS = (0.30, 0.55, -0.62), 112000.0, 12000.0, 0.9  # the low sun of a hazy day, the sky, and the exposure
TUBE, LAMP = 140000.0, 55000.0  # all four strengths are chosen by eye on small pictures, so that room and window fit into one exposure. They are not those of real lamps
TONE = "aces"  # how bright light becomes a color on the screen. G2S_TONE takes another one: pbr_neutral, filmic, aces_legacy, or linear
LAMP_AT = (0.47, 0.66)


def bytes_of(path, small=None):
    from PIL import Image

    picture = Image.open(path)
    if small:
        picture.draft("RGB", (small, small))
        picture = picture.convert("RGB").resize((small, small))
    return np.asarray(picture.convert("RGB"))


def texture(spec, name, picture, space):
    made = spec.add_texture(name=name, type=mujoco.mjtTexture.mjTEXTURE_2D, colorspace=space, width=picture.shape[1], height=picture.shape[0], nchannel=picture.shape[2])
    made.data = picture.tobytes()
    return name


def materials(spec, small):
    """Adds the scanned and the plain materials, and returns how many meters the picture of each one covers."""
    if not all(path.is_file() for path, _, _ in files()):
        raise SystemExit("run this first: python look/get_assets.py")
    wide = {}
    for surface, about in wanted()["surfaces"].items():
        wide[surface] = about["wide_m"]
        for kind in about["files"]:
            texture(spec, f"{surface} {kind}", bytes_of(PLACE / "surfaces" / f"{surface}_{kind}.jpg", small), SPACE.mjCOLORSPACE_SRGB if kind == "color" else SPACE.mjCOLORSPACE_LINEAR)
    for name, rgba in TINT.items():
        surface = MADE_OF.get(name, name)
        wide[name] = wide[surface]
        material = spec.add_material(name=name, rgba=rgba, roughness=1.0, metallic=1.0)
        for kind, role in (("color", ROLE.mjTEXROLE_RGB), ("normal", ROLE.mjTEXROLE_NORMAL), ("arm", ROLE.mjTEXROLE_ORM)):
            if kind in wanted()["surfaces"][surface]["files"]:
                material.textures[int(role)] = f"{surface} {kind}"
    for name, (rgba, metallic, roughness) in PLAIN.items():
        spec.add_material(name=name, rgba=rgba, metallic=metallic, roughness=roughness, emission=1.0 if name == "lit" else 0.0)
    return wide


def lights(spec):
    """The day outside, a tube under the ceiling, and the lamp on the desk. Nothing else gives light."""
    for light in list(spec.lights):
        spec.delete(light)
    world, kinds = spec.worldbody, mujoco.mjtLightType
    spec.add_texture(name="sky", type=mujoco.mjtTexture.mjTEXTURE_SKYBOX, builtin=mujoco.mjtBuiltin.mjBUILTIN_GRADIENT, rgb1=[0.50, 0.58, 0.68], rgb2=[0.86, 0.87, 0.88], width=256, height=256)
    world.add_light(name="sun", type=kinds.mjLIGHT_DIRECTIONAL, pos=[3, -4, 5], dir=SUN, diffuse=[1.0, 0.90, 0.78], intensity=SUN_LUX, castshadow=True, bulbradius=0.02)
    light = spec.add_texture(name="sky light", type=mujoco.mjtTexture.mjTEXTURE_2D)
    light.file, light.content_type = str(Path(mujoco.__file__).parent / "assets" / "ibl.ktx"), "image/ktx"
    world.add_light(name="sky light", type=kinds.mjLIGHT_IMAGE, texture="sky light", diffuse=[0.90, 0.95, 1.0], intensity=SKY_LUX)
    for i, y in enumerate((-0.28, 0.28)):
        world.add_light(name=f"tube {i}", type=kinds.mjLIGHT_POINT, pos=[-0.10, y, ROOM[5] - 0.09], diffuse=[1.0, 0.95, 0.84], intensity=TUBE, castshadow=True, bulbradius=0.05, range=8)
    world.add_light(name="lamp", type=kinds.mjLIGHT_SPOT, pos=[LAMP_AT[0], LAMP_AT[1] - 0.18, 0.66], dir=[0.05, -0.62, -0.78], diffuse=[1.0, 0.80, 0.52], intensity=LAMP, cutoff=42, exponent=2, castshadow=True, bulbradius=0.03, range=4)
    spec.add_text(name="filament.cg.tone_mapping", data=os.environ.get("G2S_TONE", TONE))
    for name, value in {"filament.ao.enabled": 1, "filament.cg.exposure": STOPS, "filament.vignette.enabled": 0}.items():
        spec.add_numeric(name=name, data=[value], size=1)


class Dresser:
    def __init__(self, spec, small):
        self.spec, self.wide, self.count, self.small = spec, materials(spec, small), 0, small

    def fresh(self, *names):
        shapes = {name: Shape(self.wide.get(name, 1.0)) for name in names}
        shapes.setdefault("desk", Shape(self.wide["desk"])).across = True
        return shapes

    def hang(self, body, shapes, pos=(0, 0, 0)):
        for material, shape in shapes.items():
            if shape.faces:
                self.count += 1
                name = f"seen {self.count}"
                shape.add_to(self.spec, name)
                body.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_MESH, meshname=name, material=material, pos=pos, contype=0, conaffinity=0, mass=0)

    def sheet(self, body, name, picture, middle, half, turn=-math.pi / 2, tilt=None, rough=0.75):
        """A flat picture of 2 * half meters, wide and high. It faces up, or along `tilt`, which gives its right and its upper direction."""
        texture(self.spec, name, picture, SPACE.mjCOLORSPACE_SRGB)
        material = self.spec.add_material(name=name, rgba=(0.72, 0.72, 0.72, 1), roughness=rough, metallic=0.0)  # paper is not as white as the picture
        material.textures[int(ROLE.mjTEXROLE_RGBA if picture.shape[2] == 4 else ROLE.mjTEXROLE_RGB)] = name
        right, up = tilt or ((math.cos(turn), math.sin(turn), 0), (-math.sin(turn), math.cos(turn), 0))
        right, up, shape = np.array(right, float), np.array(up, float), Shape(1.0)
        corner = lambda a, b: a * half[0] * right + b * half[1] * up
        shape.face([corner(-1, -1), corner(1, -1), corner(1, 1), corner(-1, 1)], places=[(0, 1), (1, 1), (1, 0), (0, 0)])
        shape.add_to(self.spec, name)
        return body.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_MESH, meshname=name, material=name, pos=middle, contype=0, conaffinity=0, mass=0)

    def print(self, picture):
        """A printed page. A draft makes it smaller."""
        return picture[:: 1 + bool(self.small), :: 1 + bool(self.small)].copy()

    def prop(self, name, at, turn=0.0, size=1.0, only=None, lit=None, upright=True):
        """Puts a prop of Poly Haven somewhere. `lit` is the word in the name of a material that glows."""
        c, s = math.cos(turn), math.sin(turn)
        spin = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]) if upright is True else np.asarray(upright, float)
        for told, corners, normals, places, faces, file, folder in parts(name, only):
            material = f"{name} {told['name']}"
            if self.spec.material(material) is None:
                look = told["pbrMetallicRoughness"]
                glows, clear = bool(lit) and lit in told["name"], told.get("alphaMode") == "BLEND"
                made = self.spec.add_material(name=material, rgba=(1, 1, 1, 0.15 if clear else 1), roughness=1.0, metallic=0.0 if clear or glows else 1.0, emission=1.0 if glows else 0.0)
                if not clear:
                    found = {"color": look.get("baseColorTexture"), "normal": told.get("normalTexture"), "arm": look.get("metallicRoughnessTexture")}
                    for kind, role in (("color", ROLE.mjTEXROLE_RGB), ("normal", ROLE.mjTEXROLE_NORMAL), ("arm", ROLE.mjTEXROLE_ORM)):
                        if found[kind]:
                            path = picture_of(file, folder, found[kind]["index"])
                            if self.spec.texture(path.name) is None:
                                texture(self.spec, path.name, bytes_of(path, self.small), SPACE.mjCOLORSPACE_SRGB if kind == "color" else SPACE.mjCOLORSPACE_LINEAR)
                            made.textures[int(role)] = path.name
            mesh_name = f"{material} {len(corners)} {size} {only}"
            if self.spec.mesh(mesh_name) is None:  # several pieces of the same kind share one shape
                mesh = self.spec.add_mesh(name=mesh_name)
                mesh.inertia = mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL
                mesh.uservert, mesh.usernormal, mesh.usertexcoord = (size * corners).ravel(), normals.ravel(), np.asarray(places, float).ravel()
                mesh.userface = mesh.userfacenormal = mesh.userfacetexcoord = faces.astype(int).ravel()
            self.count += 1
            quat = np.zeros(4)
            mujoco.mju_mat2Quat(quat, spin.ravel())
            self.spec.worldbody.add_geom(name=f"seen {self.count}", type=mujoco.mjtGeom.mjGEOM_MESH, meshname=mesh_name, material=material, pos=at, quat=quat, contype=0, conaffinity=0, mass=0)

def between(shape, low, high, soft=0.003, shift=(0, 0)):
    shape.block([(a + b) / 2 for a, b in zip(low, high)], [(b - a) / 2 for a, b in zip(low, high)], soft=soft, shift=shift)


def room(d):
    """Walls, floor, ceiling, the window, and the desk."""
    s = d.fresh("wall", "dado", "ceiling", "floor", "metal", "steel", "dark steel", "black", "leather", "glass", "brass", "concrete")
    x0, x1, y0, y1, z0, z1 = ROOM
    thick, rail = 0.10, 0.24
    between(s["floor"], (x0 - thick, y0 - thick, z0 - 0.06), (x1 + thick, y1 + thick, z0))
    between(s["ceiling"], (x0 - thick, y0 - thick, z1), (x1 + 0.45, y1 + thick, z1 + 0.10))
    left, right, top = WINDOW
    for shape, low, high in ((s["dado"], z0, rail), (s["wall"], rail, z1)):  # side walls and the wall behind the robot
        between(shape, (x0 - thick, y0 - thick, low), (x1 + thick, y0, high))
        between(shape, (x0 - thick, y1, low), (x1 + thick, y1 + thick, high))
        between(shape, (x0 - thick, y0, low), (x0, y1, high))
        for a, b in ((y0, left), (right, y1)):
            between(shape, (x1 - 0.02, a, low), (x1 + thick, b, high))
    between(s["wall"], (x1 - 0.02, left, top), (x1 + thick, right, z1))
    between(s["dado"], (x1 - 0.02, left, z0), (x1 + thick, right, -0.04))
    for a, b in (((x0, y0, rail), (x1 - 0.02, y0 + 0.014, rail + 0.03)), ((x0, y1 - 0.014, rail), (x1 - 0.02, y1, rail + 0.03)), ((x0, y0, rail), (x0 + 0.014, y1, rail + 0.03))):
        between(s["desk"], a, b)
    # the window: a steel frame, the pane, and a round grille to speak through
    f = 0.022
    for low, high in (((left, 0.0), (left + 0.045, top)), ((right - 0.045, 0.0), (right, top)), ((left, top - 0.045), (right, top)), ((left, lay.SLOT_HIGH), (right, lay.SLOT_HIGH + 0.018))):
        between(s["metal"], (x1 - f, *low), (x1 + f, *high), soft=0.004)
    for side in (-1, 1):
        a, b = sorted((side * 0.13, side * (right - 0.045)))
        between(s["metal"], (x1 - 0.02, a, 0.0), (x1 + 0.02, b, lay.SLOT_HIGH), soft=0.003)
        between(s["metal"], (x1 - 0.016, side * 0.335 - 0.012, lay.SLOT_HIGH), (x1 + 0.016, side * 0.335 + 0.012, top), soft=0.003)
    between(s["glass"], (x1 - 0.003, left, lay.SLOT_HIGH), (x1 + 0.003, right, top), soft=0.0005)
    for r, z in ((0.062, 0), (0.046, 0.0), (0.030, 0.0), (0.014, 0.0)):
        for i in range(36):
            a, b = 2 * math.pi * i / 36, 2 * math.pi * (i + 1) / 36
            p, q = [(x1 - 0.007, r * math.cos(t), 0.36 + r * math.sin(t)) for t in (a, b)]
            p2, q2 = [(x1 - 0.007, (r - 0.007) * math.cos(t), 0.36 + (r - 0.007) * math.sin(t)) for t in (a, b)]
            s["steel"].face([p, q, q2, p2])
            s["steel"].face([p2, q2, q, p])
    # the desk: a board with a softer edge, drawers below, and a writing mat let into the top
    between(s["desk"], (-0.27, y0, -0.040), (x1 + 0.36, y1, -0.0022), soft=0.006)
    between(s["leather"], (0.20, -0.335, -0.004), (0.655, 0.52, 0.0), soft=0.0012)
    for a in (y0 + 0.03, 0.42):
        between(s["desk"], (-0.20, a, z0 + 0.05), (0.62, a + 0.66, -0.040), soft=0.004, shift=(0.3, a))
        for k in range(3):
            z = -0.075 - 0.21 * k
            between(s["desk"], (-0.214, a + 0.02, z - 0.19), (-0.199, a + 0.64, z), soft=0.004, shift=(0.7 * k, a))
            between(s["brass"], (-0.232, a + 0.27, z - 0.085), (-0.214, a + 0.39, z - 0.072), soft=0.003)
    for y in (-lay.DRAWER[2] - 0.010, lay.DRAWER[2] + 0.010):  # the rails of the drawer
        between(s["steel"], (0.325, y - 0.006, 0.0), (x1 + 0.28, y + 0.006, 0.010), soft=0.002)
    # the plate below the robot, with four bolts
    between(s["dark steel"], (-0.13, -0.13, -0.002), (0.13, 0.13, 0.0), soft=0.001)
    for a in (-0.112, 0.112):
        for b in (-0.112, 0.112):
            s["steel"].turned((a, b, 0), [(0.010, 0), (0.010, 0.006), (0.008, 0.008), (0, 0.008)], sides=6)
    d.hang(d.spec.worldbody, s)


def outside(d):
    """Snow, a road with a barrier, blocks of concrete, a wall, and a lamp."""
    s = d.fresh("ground", "snow", "concrete", "signal red", "signal white", "dark steel", "metal", "black")
    x = lay.GLASS_X
    s["ground"].face([(x + 0.1, -7, GROUND), (11, -7, GROUND), (11, 9, GROUND), (x + 0.1, 9, GROUND)])
    dice = np.random.default_rng(7)

    def bank(low, high, along, tall, seed):
        """A bank of pushed snow along y."""
        w = np.random.default_rng(seed).uniform(0, 6.28, 4)
        xs, ys = np.linspace(low, high, 14), np.linspace(*along, 90)
        z = lambda a, b: GROUND - 0.03 + tall * max(0.0, math.sin(math.pi * (a - low) / (high - low))) ** 0.8 * (0.75 + 0.2 * math.sin(1.7 * b + w[0]) + 0.13 * math.sin(4.3 * b + 2 * a + w[1]) + 0.05 * math.sin(13 * b + 7 * a + w[2]))
        grid = np.array([[z(a, b) for b in ys] for a in xs])
        dx, dy = np.gradient(grid, xs, ys)
        n = np.dstack([-dx, -dy, np.ones_like(grid)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        for i in range(len(xs) - 1):
            for j in range(len(ys) - 1):
                ring = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                s["snow"].face([(xs[p], ys[q], grid[p, q]) for p, q in ring], [n[k] for k in ring], [(xs[p], ys[q]) for p, q in ring])

    bank(7.6, 10.2, (-7, 9), 0.75, 1)
    bank(1.1, 1.7, (1.2, 9), 0.35, 2)
    bank(1.1, 1.7, (-7, -1.3), 0.35, 3)
    for i in range(9):  # a wall of concrete panels with wire on top
        y = -7 + 1.9 * i
        between(s["concrete"], (10.5, y + 0.01, GROUND), (10.66, y + 1.88, GROUND + 2.9), soft=0.02, shift=(i * 0.7, 0))
        between(s["concrete"], (10.40, y - 0.10, GROUND), (10.72, y + 0.10, GROUND + 3.05), soft=0.02, shift=(0, i * 0.3))
        between(s["snow"], (10.44, y + 0.01, GROUND + 2.9), (10.70, y + 1.88, GROUND + 2.96), soft=0.02)
        between(s["dark steel"], (10.56, y - 0.02, GROUND + 3.0), (10.60, y + 0.02, GROUND + 3.65), soft=0.004)
        for z in (3.18, 3.34, 3.50, 3.64):
            between(s["dark steel"], (10.578, y, GROUND + z), (10.583, y + 1.9, GROUND + z + 0.005), soft=0.001)
    # the barrier across the road
    bx, by, bz = 4.3, -1.55, GROUND + 1.0
    between(s["metal"], (bx - 0.16, by - 0.45, GROUND), (bx + 0.16, by - 0.10, GROUND + 1.12), soft=0.02)
    between(s["snow"], (bx - 0.17, by - 0.46, GROUND + 1.12), (bx + 0.17, by - 0.09, GROUND + 1.15), soft=0.012)
    for i in range(11):
        s["signal red" if i % 2 else "signal white"].block((bx, by + 0.42 * (i + 0.5) - 0.3, bz), (0.022, 0.21, 0.055), soft=0.008)
    between(s["dark steel"], (bx - 0.03, by + 4.25, GROUND), (bx + 0.03, by + 4.31, bz - 0.05), soft=0.005)
    d.hang(d.spec.worldbody, s)
    for at, turn in (((6.3, -2.2, GROUND), 1.50), ((6.4, -0.3, GROUND), 1.62), ((6.25, 1.8, GROUND), 1.55), ((2.9, 2.9, GROUND), 0.2)):
        d.prop("barrier", at, turn)
    d.prop("streetlamp", (7.1, 0.95, GROUND), math.pi / 2)


def furnish(d, plan):
    """The things that somebody who works here has around."""
    x0, x1, y0, y1, z0, z1 = ROOM
    world = d.spec.worldbody
    d.prop("lamp", (LAMP_AT[0], LAMP_AT[1] + 0.02, 0.0), math.pi, lit="_light")
    d.prop("tube", (-0.10, 0, z1), math.pi / 2, only=("lights_d",), lit="_glass")
    d.prop("camera", (0.386, 0.12, 1.185), size=0.6, upright=[[0, 0, 1], [1, 0, 0], [0, 1, 0]])  # looks straight down. Its glass ends just above the place of the camera "desk"
    d.prop("clock", (0.18, y0 + 0.002, 1.02), upright=np.array([[-1, 0, 0], [0, -1, 0], [0, 0, 1.0]]))
    d.prop("fuses", (-0.95, y0 + 0.10, 0.62), 0.0, 0.8)
    d.prop("shelves", (-0.84, y0 + 0.26, z0), 0.0, 0.092)  # its file counts in tenths of a meter
    boards = [z0 + 0.0092 * k for k in (13, 64, 114.5)]  # the upper sides of the three lowest boards
    d.prop("carton", (-1.04, y0 + 0.27, boards[0]), 0.1, 0.75)
    d.prop("carton", (-0.62, y0 + 0.25, boards[1]), 1.45, 0.75)
    for i in range(6):
        d.prop("binders", (-1.38, y0 + 0.22 + 0.006 * (i % 3), boards[1] + 0.0265 * i), 0.05 * (i % 2), only=("closed",))
    d.prop("binders", (0.02, -0.72, 0.0), 1.9, only=("closed",))
    d.prop("binders", (0.03, -0.73, 0.027), 1.6, only=("closed",))
    d.prop("thermos", (0.30, -0.93, 0.0), 2.2)
    d.prop("pens", (0.27, -0.70, 0.0737), 0.4, only=("pencilcup",))
    d.prop("pens", (0.15, 0.70, 0.0265), 1.2, only=("pen_blue",))
    s = d.fresh("paper", "black", "steel", "dark steel", "red", "green", "signal white")
    between(s["dark steel"], (0.376, 0.110, 1.33), (0.396, 0.130, z1), soft=0.003)  # the camera hangs on this rod
    s["paper"].block((0.60, 0.335, 0.006), (0.0375, 0.05, 0.006), soft=0.001)  # the calendar is a block of sheets
    between(s["black"], (0.345, 0.285, 0.0), (0.475, 0.485, 0.002), soft=0.001)  # the list lies in a thin holder
    dice = np.random.default_rng(3)
    for i in range(14):  # a pile of forms, not quite straight
        s["paper"].block((0.10 + dice.normal(0, 0.002), 0.72 + dice.normal(0, 0.002), 0.0008 + 0.0016 * i), (0.105, 0.1485, 0.0007), soft=0.0002, turn=dice.normal(0, 0.02))
    d.hang(world, s)
    d.sheet(world, "calendar", printed.calendar(plan["today"]), (0.60, 0.335, 0.0122), (0.050, 0.0375))
    d.sheet(world, "city list", printed.city_list(), (0.41, 0.385, 0.0023), (0.090, 0.055))
    d.sheet(world, "notice", printed.label("COMPARE ALL PAPERS", 150, 22, tall=8.0), (x1 - 0.0045, 0.0, 0.52), (0.110, 0.016), tilt=((0, -1, 0), (0, 0, 1)))


def machine(d):
    """The drawer, and the bar with its two stamps."""
    steel = d.fresh("steel", "tray")
    near, far, wide = lay.DRAWER
    between(steel["tray"], (near, -wide, 0.0012), (far, wide, lay.PLATE), soft=0.0015)
    between(steel["steel"], (lay.LIP_X - 0.004, -0.05, 0.002), (lay.LIP_X + 0.004, 0.05, lay.LIP_HIGH), soft=0.002)
    d.hang(d.spec.body("drawer"), steel)
    bar = d.fresh("steel", "dark steel", "brass")
    for side in (-1, 1):
        low, high = sorted((side * (lay.PAD + 0.002), side * (lay.PAD + 0.016)))
        between(bar["steel"], (lay.DOC_X + low, -0.60, 0.082), (lay.DOC_X + high, -0.165, 0.094), soft=0.002)
    for y in (-0.166, -0.235, -0.304):
        between(bar["steel"], (lay.DOC_X - lay.PAD - 0.016, y - 0.004, 0.0835), (lay.DOC_X + lay.PAD + 0.016, y + 0.004, 0.0925), soft=0.001)
    d.hang(d.spec.body("bar"), bar)
    thick, width, low, high = lay.KNOB
    for color in lay.STAMPS:
        s = d.fresh(color, "steel", "black", "brass")
        between(s["black"], (-lay.PAD, -lay.PAD, lay.PAD_HIGH), (lay.PAD, lay.PAD, lay.PAD_HIGH + 0.005), soft=0.001)
        between(s[color], (-lay.PAD, -lay.PAD, lay.PAD_HIGH + 0.005), (lay.PAD, lay.PAD, lay.PAD_HIGH + 0.014), soft=0.002)
        between(s["steel"], (-0.006, -0.006, lay.PAD_HIGH + 0.012), (0.006, 0.006, low + 0.01), soft=0.002)
        for i in range(7):  # the spring
            z = lay.PAD_HIGH + 0.017 + 0.0042 * i
            s["steel"].turned((0, 0, z), [(0.0095, 0), (0.0115, 0.0009), (0.0095, 0.0018), (0.0080, 0.0009), (0.0095, 0)], sides=20)
        between(s[color], (-thick, -width, low), (thick, width, high), soft=0.005)
        between(s["brass"], (-thick - 0.0012, -width - 0.0012, low), (thick + 0.0012, width + 0.0012, low + 0.008), soft=0.001)
        d.hang(d.spec.body(color), s)
    s = d.fresh("metal", "steel", "dark steel", "black")
    x = lay.DOC_X
    between(s["metal"], (x - 0.060, -0.62, 0.0), (x + 0.060, -0.34, 0.074), soft=0.007)
    between(s["metal"], (x - 0.060, -0.62, 0.100), (x + 0.060, -0.36, 0.128), soft=0.007)
    for side in (-1, 1):
        a, b = sorted((x + side * 0.046, x + side * 0.060))
        between(s["metal"], (a, -0.62, 0.070), (b, -0.36, 0.104), soft=0.003)
    for a in (-0.045, 0.045):
        for y in (-0.60, -0.38):
            s["steel"].turned((x + a, y, 0.128), [(0.005, 0), (0.004, 0.0025), (0, 0.003)], sides=14)
    d.hang(d.spec.worldbody, s)
    d.sheet(d.spec.worldbody, "case label", printed.label("VISA STAMPS", 80, 20, tall=7.0), (x - 0.0603, -0.48, 0.040), (0.055, 0.0138), tilt=((0, -1, 0), (0, 0, 1)))


def papers(d, plan, turns):
    """What these travellers, counted from 0, lay into the drawer. Every page and every mark is there from the start, and show() moves those that are not needed out of sight."""
    hx, hy, hz = lay.PASSPORT
    s = d.fresh("cover", "paper")
    between(s["cover"], (-hx, -hy, -hz), (hx, hy, -hz + 0.0016), soft=0.0006)
    for side in (-1, 1):  # two blocks of pages with the fold between them
        a, b = sorted((side * 0.0006, side * (hy - 0.0015)))
        between(s["paper"], (-hx + 0.0012, a, -hz + 0.0014), (hx - 0.0012, b, hz - 0.0002), soft=0.0008)
    body = d.spec.body("passport")
    d.hang(body, s)
    for turn in turns:
        d.sheet(body, f"passport page {turn}", d.print(printed.passport(plan["travellers"][turn]["passport"])), (0, 0, hz), (hy - 0.0008, hx - 0.0008))
    for color in lay.STAMPS:
        d.sheet(body, f"{color} ink", printed.ink(color, plan["today"]), (0, 0, -3.0), (lay.PAD, lay.PAD), rough=0.9)
    px, py, pz = lay.PERMIT
    s = d.fresh("paper")
    between(s["paper"], (-px, -py, -pz), (px, py, pz - 0.0002), soft=0.0005)
    body = d.spec.body("permit")
    d.hang(body, s)
    for turn in turns:
        d.sheet(body, f"permit page {turn}", d.print(printed.permit(plan["travellers"][turn]["permit"])), (0, 0, pz), (py - 0.0003, px - 0.0003))


def dress(plan, turns=None, surroundings=True, small=None):
    """`turns` names the travellers whose papers will be seen, and without it all are. `small` makes a draft for a computer with little memory: scanned pictures of so many pixels, and the contact shapes of the robot."""
    spec = scene.build(seen=not small)
    spec.stat.extent, spec.stat.center = 3.0, [0.3, 0, 0.2]
    spec.visual.map.znear, spec.visual.map.zfar = 0.006, 20
    for geom in list(spec.geoms):
        if geom.parent.name.startswith("robot/") and geom.classname and (small or "visual" in geom.classname.name):
            geom.contype = geom.conaffinity = 0
            geom.group = 2  # the renderer hides the contact shapes of a draft otherwise
        elif geom.name != "robot/wrist camera":
            spec.delete(geom)
    for name in ("drawer", "bar", "red", "green", "passport", "permit"):  # the weight is never used, but a body that moves needs one
        body = spec.body(name)
        body.mass, body.inertia, body.explicitinertial = 1.0, [1.0, 1.0, 1.0], True
    for body in spec.bodies:
        if body.name.endswith("finger"):
            body.explicitinertial = True
    d = Dresser(spec, small)
    lights(spec)
    room(d)
    machine(d)
    papers(d, plan, range(len(plan["travellers"])) if turns is None else turns)
    if surroundings:
        outside(d)
        furnish(d, plan)
    return spec


def show(model, turn, marks):
    """Shows the papers of this traveller, and the marks of the stamps on the passport. Each mark is a color and a place in meters."""
    for paper, half in (("passport", lay.PASSPORT), ("permit", lay.PERMIT)):
        for k in range(lay.TRAVELLERS):
            page = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, f"{paper} page {k}")
            if page >= 0:
                model.geom_pos[page] = (0, 0, half[2] if k == turn else -3.0)
            elif k == turn:
                raise ValueError(f"this view was made without the papers of traveller {turn + 1}")
    for color in lay.STAMPS:
        model.geom_pos[model.geom(f"{color} ink").id] = (0, 0, -3.0)
    for k, (color, x, y) in enumerate(marks):
        model.geom_pos[model.geom(f"{color} ink").id] = (x, y, lay.PASSPORT[2] + 0.0002 + 0.0001 * k)

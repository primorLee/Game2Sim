"""Dresses the desk as a checkpoint booth on a winter day. Only pictures use it.

dress() builds the bodies and joints of env/scene.py once more, throws away every shape that only contact needs, and hangs the seen shapes
onto the same bodies. Nothing in the dressed model has contact, and nobody steps it. Nothing follows the artwork of the game.
"""

import math
import os
from pathlib import Path

import mujoco
import numpy as np

from env import arms
from env import layout as lay
from env import scene
from env.papers import TODAY
from env.rules import NUMBERS, penalty
from look import people, printed
from look.get_assets import PLACE, files, wanted
from look.props import parts, picture_of
from look.shapes import Shape

ROLE, SPACE = mujoco.mjtTextureRole, mujoco.mjtColorSpace
ROOM = (-1.35, lay.GLASS_X, -1.15, 1.15, lay.FLOOR, 1.55)  # the inside: x, y, and from the floor to the ceiling
WINDOW = (-0.62, 0.62, 0.92)  # its two sides along y, and its upper edge
GROUND = people.GROUND
TINT = {"wall": (0.80, 0.74, 0.58, 1), "dado": (0.26, 0.38, 0.31, 1), "ceiling": (0.86, 0.84, 0.78, 1), "desk": (1.0, 0.92, 0.80, 1), "floor": (0.75, 0.66, 0.56, 1), "ground": (1, 1, 1, 1),
        "concrete": (0.82, 0.82, 0.80, 1), "metal": (0.55, 0.66, 0.58, 1), "leather": (0.62, 0.78, 0.62, 1), "cover": (0.60, 0.28, 0.22, 1), "snow": (1, 1, 1, 1),
        "plate": (1.0, 0.95, 0.86, 1), "red wood": (0.95, 0.07, 0.05, 1), "green wood": (0.05, 0.55, 0.16, 1)}
MADE_OF = {"dado": "wall", "ceiling": "wall", "cover": "leather", "red wood": "desk", "green wood": "desk"}  # the same surface in another shade
PALE = {"red wood", "green wood"}  # painted thinly, so that the grain shows and the brown does not
GRAY = {"coat", "knit"}  # cloth whose own color is taken out, so that it can be dyed
WIDE = {"plate": 0.50, "red wood": 0.16, "green wood": 0.16}  # m, where the picture should cover less than it did on the thing that was scanned
# color, metallic, roughness
PLAIN = {"steel": ((0.56, 0.57, 0.58, 1), 1.0, 0.34), "dark steel": ((0.20, 0.21, 0.22, 1), 1.0, 0.45), "boots": ((0.022, 0.020, 0.020, 1), 0.0, 0.55), "eye": ((0.60, 0.58, 0.54, 1), 0.0, 0.25), "wire": ((0.10, 0.09, 0.08, 1), 1.0, 0.35), "black": ((0.02, 0.02, 0.022, 1), 0.0, 0.5), "paper": ((0.78, 0.74, 0.62, 1), 0.0, 0.9),
         "red": ((0.42, 0.02, 0.02, 1), 0.0, 0.32), "green": ((0.02, 0.20, 0.07, 1), 0.0, 0.32), "signal red": ((0.55, 0.03, 0.02, 1), 0.0, 0.5), "signal white": ((0.80, 0.80, 0.78, 1), 0.0, 0.5),
         "brass": ((0.62, 0.44, 0.17, 1), 1.0, 0.35), "glass": ((0.03, 0.04, 0.04, 0.06), 0.0, 0.05), "lit": ((1.0, 0.86, 0.60, 1), 0.0, 0.6)}
SUN, SUN_LUX, SKY_LUX, STOPS = (0.30, 0.55, -0.62), 179200.0, 12000.0, 0.9  # the low sun, the sky, and the exposure. look/stills.py --search took a sun 1.6 times as strong as the one before, out of 27 mixtures
TUBE, LAMP = 120000.0, 190000.0  # all four strengths are chosen by eye on small pictures, so that room and window fit into one exposure. They are not those of real lamps
TONE = "aces"  # how bright light becomes a color on the screen. G2S_TONE takes another one: pbr_neutral, filmic, aces_legacy, or linear
LAMP_AT = (0.47, 0.66)
BOOK, NEWS = (0.413, 0.385), (0.585, 0.385)  # the middle of the rule book and of the bulletin on the desk
CLOCK, PRINTER = (0.318, 0.425, 0.022, 0.034), (0.318, 0.378, -0.300, -0.205, 0.052)  # as in env/scene.py
SLIPS = 16  # so many citations can be seen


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


def tint(spec, wide, name, surface, rgba):
    """A material with the pictures of a scanned surface, in another color."""
    wide[name] = WIDE.get(name, wide[surface])
    material = spec.add_material(name=name, rgba=rgba, roughness=1.0, metallic=1.0)
    for kind, role in (("color", ROLE.mjTEXROLE_RGB), ("normal", ROLE.mjTEXROLE_NORMAL), ("arm", ROLE.mjTEXROLE_ORM)):
        if kind in wanted()["surfaces"][surface]["files"]:
            material.textures[int(role)] = f"{surface} pale" if kind == "color" and name in PALE else f"{surface} {kind}"


def materials(spec, small):
    """Adds the scanned and the plain materials, and returns how many meters the picture of each one covers."""
    if not all(path.is_file() for path, _, _ in files()):
        raise SystemExit("run this first: python look/get_assets.py")
    wide = {}
    for surface, about in wanted()["surfaces"].items():
        wide[surface] = about["wide_m"]
        for kind in about["files"]:
            picture = bytes_of(PLACE / "surfaces" / f"{surface}_{kind}.jpg", small)
            if kind == "color" and surface in GRAY:
                gray = picture.mean(axis=2, keepdims=True)
                picture = np.clip(np.repeat(gray * 200 / gray.mean(), 3, axis=2), 0, 255).astype(np.uint8)
            if kind == "color" and surface in {MADE_OF[name] for name in PALE}:
                gray = picture.mean(axis=2, keepdims=True)
                texture(spec, f"{surface} pale", np.clip(np.repeat(110 + 1.2 * (gray - gray.mean()) + 60, 3, axis=2), 0, 255).astype(np.uint8), SPACE.mjCOLORSPACE_SRGB)
            texture(spec, f"{surface} {kind}", picture, SPACE.mjCOLORSPACE_SRGB if kind == "color" else SPACE.mjCOLORSPACE_LINEAR)
    for name, rgba in TINT.items():
        tint(spec, wide, name, MADE_OF.get(name, name), rgba)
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

    def tinted(self, name, surface, rgba):
        tint(self.spec, self.wide, name, surface, rgba)

    def leaf(self, body, name, picture, middle, half, high, turn=-math.pi / 2, rough=0.8, rows=13, columns=25):
        """A printed sheet that is not flat. `high` gives its height in m for a place from -1 to 1 across and from -1 to 1 upward, as the reader sees it."""
        texture(self.spec, name, picture, SPACE.mjCOLORSPACE_SRGB)
        material = self.spec.add_material(name=name, rgba=(0.72, 0.72, 0.72, 1), roughness=rough, metallic=0.0)
        material.textures[int(ROLE.mjTEXROLE_RGBA if picture.shape[2] == 4 else ROLE.mjTEXROLE_RGB)] = name
        c, s = math.cos(turn), math.sin(turn)
        across, upward = np.linspace(-1, 1, columns), np.linspace(-1, 1, rows)
        points = [[(a * half[0] * c - b * half[1] * s, a * half[0] * s + b * half[1] * c, high(a, b)) for a in across] for b in upward]
        shape = Shape(1.0)
        shape.skin(points, places=[[((a + 1) / 2, (1 - b) / 2) for a in across] for b in upward])
        shape.add_to(self.spec, name)
        return body.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_MESH, meshname=name, material=name, pos=middle, contype=0, conaffinity=0, mass=0)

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

    def disc(self, body, name, picture, middle, wide, rough=0.75, sides=64):
        """A round picture that faces up, `wide` from its middle to its edge. The corners of the picture are cut off in the shape, because the renderer paints them even where the picture is clear."""
        texture(self.spec, name, picture, SPACE.mjCOLORSPACE_SRGB)
        material = self.spec.add_material(name=name, rgba=(0.72, 0.72, 0.72, 1), roughness=rough, metallic=0.0)
        material.textures[int(ROLE.mjTEXROLE_RGB)] = name
        shape, turns = Shape(1.0), [2 * math.pi * i / sides for i in range(sides)]
        shape.face([(wide * math.sin(a), -wide * math.cos(a), 0) for a in turns], places=[((1 + math.cos(a)) / 2, (1 - math.sin(a)) / 2) for a in turns])
        shape.add_to(self.spec, name)
        return body.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_MESH, meshname=name, material=name, pos=middle, contype=0, conaffinity=0, mass=0)

    def print(self, picture):
        """A printed page. A draft makes it smaller."""
        step = 1 if not self.small else 2 if self.small > 64 else 4
        return picture[::step, ::step].copy()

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
    # the window: a steel frame, the pane, and a round plate with small holes to speak through
    f = 0.022
    for low, high in (((left, 0.0), (left + 0.045, top)), ((right - 0.045, 0.0), (right, top)), ((left, top - 0.045), (right, top)), ((left, lay.SLOT_HIGH), (right, lay.SLOT_HIGH + 0.018))):
        between(s["metal"], (x1 - f, *low), (x1 + f, *high), soft=0.004)
    for side in (-1, 1):
        a, b = sorted((side * 0.13, side * (right - 0.045)))
        between(s["metal"], (x1 - 0.02, a, 0.0), (x1 + 0.02, b, lay.SLOT_HIGH), soft=0.003)
        between(s["metal"], (x1 - 0.016, side * 0.335 - 0.012, lay.SLOT_HIGH), (x1 + 0.016, side * 0.335 + 0.012, top), soft=0.003)
    between(s["glass"], (x1 - 0.003, left, lay.SLOT_HIGH), (x1 + 0.003, right, top), soft=0.0005)
    grille(s)
    # the desk: a board with a softer edge, drawers below, and a writing mat let into the top
    near, half = lay.BAY
    for low, high in (((near, y0), (x1 + 0.36, y1)), ((-0.27, y0), (near, -half)), ((-0.27, half), (near, y1))):
        between(s["desk"], (*low, -0.040), (*high, -0.0022), soft=0.004)
    between(s["leather"], (0.262, -0.335, -0.004), (0.655, 0.52, 0.0), soft=0.0012)
    for a in (y0 + 0.03, 0.42):
        between(s["desk"], (-0.20, a, z0 + 0.05), (0.62, a + 0.66, -0.040), soft=0.004, shift=(0.3, a))
        for k in range(2):
            z = -0.075 - 0.21 * k
            between(s["desk"], (-0.214, a + 0.02, z - 0.19), (-0.199, a + 0.64, z), soft=0.004, shift=(0.7 * k, a))
            between(s["brass"], (-0.232, a + 0.27, z - 0.085), (-0.214, a + 0.39, z - 0.072), soft=0.003)
    for y in (-lay.DRAWER[2] - 0.010, lay.DRAWER[2] + 0.010):  # the rails of the drawer
        between(s["steel"], (0.325, y - 0.006, 0.0), (x1 + 0.28, y + 0.006, 0.010), soft=0.002)
    if not arms.this_robot().wheels:  # the column below an arm that is bolted down
        between(s["metal"], (-0.11, -0.11, z0 + 0.012), (0.11, 0.11, -0.012), soft=0.006)
        between(s["dark steel"], (-0.19, -0.19, z0), (0.19, 0.19, z0 + 0.012), soft=0.003)
        plate(s)
    d.hang(d.spec.worldbody, s)


def grille(s):
    """The round metal plate on the pane with the small holes to speak through. It lies on the side of the robot."""
    back, front, wide, middle, sides = lay.GLASS_X - 0.003, lay.GLASS_X - 0.008, 0.066, 0.20, 60
    ring = lambda x, r, y=0.0, z=0.0, n=sides: [(x, y - r * math.cos(2 * math.pi * i / n), middle + z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    low, rim, top = ring(back, wide), ring(front + 0.0015, wide), ring(front, wide - 0.0015)
    s["steel"].face(top)
    for a, b in ((low, rim), (rim, top)):
        for i in range(sides):
            k = (i + 1) % sides
            s["steel"].face([a[i], a[k], b[k], b[i]])
    for many, far in ((1, 0.0), (6, 0.015), (12, 0.030), (18, 0.045)):
        for i in range(many):
            t = 2 * math.pi * i / many
            s["black"].face(ring(front - 0.0002, 0.0036, far * math.cos(t), far * math.sin(t), 14))


def plate(s):
    """The plate on the column, with the bolts that hold the robot."""
    between(s["dark steel"], (-0.13, -0.13, -0.012), (0.13, 0.13, 0.0), soft=0.002)
    for a in (-0.112, 0.112):
        for b in (-0.112, 0.112):
            s["steel"].turned((a, b, 0), [(0.010, 0), (0.010, 0.006), (0.008, 0.008), (0, 0.008)], sides=6)


def outside(d):
    """Snow, a road with a barrier, blocks of concrete, a wall, and a lamp."""
    s = d.fresh("ground", "snow", "concrete", "signal red", "signal white", "dark steel", "metal", "black")
    x = lay.GLASS_X
    s["ground"].face([(x + 0.1, -7, GROUND), (11, -7, GROUND), (11, 9, GROUND), (x + 0.1, 9, GROUND)])
    dice = np.random.default_rng(7)

    def bank(low, high, along, tall, seed):
        """Snow that a plough pushed aside, along y: a slope with lumps and a ragged foot."""
        dice_here = np.random.default_rng(seed)
        xs, ys = np.linspace(low, high, 40), np.linspace(*along, 220)
        x_, y_ = np.meshgrid(xs, ys, indexing="ij")
        share = (x_ - low) / (high - low)
        grid = np.sin(np.pi * np.clip(share, 0, 1)) ** 0.7 * (0.72 + 0.10 * np.sin(1.3 * y_ + seed))
        for size, strong in ((0.9, 0.20), (0.35, 0.12), (0.14, 0.055)):  # lumps of three sizes
            for _ in range(int((along[1] - along[0]) * (high - low) / size**2)):
                px, py, r = dice_here.uniform(low, high), dice_here.uniform(*along), size * dice_here.uniform(0.35, 0.7)
                grid += strong * dice_here.uniform(0.3, 1.0) * np.exp(-(((x_ - px) ** 2 + (y_ - py) ** 2) / r**2) ** 1.5) * np.clip(4 * share * (1 - share), 0, 1)
        s["snow"].skin(np.dstack([x_, y_, GROUND - 0.04 + tall * grid]), places=np.dstack([x_, y_]), flip=True)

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


def furnish(d):
    """The things that somebody who works here has around."""
    x0, x1, y0, y1, z0, z1 = ROOM
    world = d.spec.worldbody
    d.prop("lamp", (LAMP_AT[0], LAMP_AT[1] + 0.02, 0.0), math.pi, lit="_light")
    bulb = d.fresh("lit")
    bulb["lit"].turned((LAMP_AT[0], LAMP_AT[1] - 0.165, 0.655), [(0, 0), (0.020, 0.006), (0.030, 0.022), (0.030, 0.038), (0.016, 0.062), (0, 0.064)], sides=20)
    d.hang(world, bulb)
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
    d.prop("binders", (0.02, -0.92, 0.0), 1.9, only=("closed",))
    d.prop("binders", (0.03, -0.93, 0.027), 1.6, only=("closed",))
    d.prop("thermos", (0.30, -0.93, 0.0), 2.2)
    d.prop("pens", (0.27, -0.70, 0.0737), 0.4, only=("pencilcup",))
    d.prop("pens", (0.15, 0.70, 0.0265), 1.2, only=("pen_blue",))
    s = d.fresh("paper", "black", "steel", "dark steel", "red", "green", "signal white")
    between(s["dark steel"], (0.376, 0.110, 1.33), (0.396, 0.130, z1), soft=0.003)  # the camera hangs on this rod
    dice = np.random.default_rng(3)
    for i in range(14):  # a pile of forms, not quite straight
        s["paper"].block((0.10 + dice.normal(0, 0.002), 0.72 + dice.normal(0, 0.002), 0.0008 + 0.0016 * i), (0.105, 0.1485, 0.0007), soft=0.0002, turn=dice.normal(0, 0.02))
    d.hang(world, s)
    d.leaf(world, "daily report", d.print(printed.form()), (0.10, 0.72, 0.0237), (0.105, 0.1485), lambda a, b: 0.0025 * max(0.0, a * b - 0.3) ** 2, rough=0.9)
    desk_things(d)


def desk_things(d):
    """What the inspector works with: the rule book, the bulletin, the clock, the horn, and the machine that prints citations."""
    world = d.spec.worldbody
    s = d.fresh("cover", "paper", "metal", "steel", "dark steel", "brass", "black", "plate")
    bx, by = BOOK
    half = (0.060, 0.100)  # the open book: half its height, and the width of one page
    booklet(s, half, 0.0, 0.010, middle=(bx, by))
    page = lambda a: page_high(abs(a), 0.0, 0.010)
    for name, side, picture in (("rules", 1, printed.rule_page(1000 * half[1] - 4, 2000 * half[0] - 4)), ("cities", -1, printed.city_page(1000 * half[1] - 4, 2000 * half[0] - 4))):
        d.leaf(world, name, d.print(picture), (bx, by + side * half[1] / 2, 0.0002), (half[1] / 2 - 0.002, half[0] - 0.002), lambda a, b, side=side: page((a - side) / 2))
    d.leaf(world, "bulletin", d.print(printed.bulletin()), (*NEWS, 0.0004), (0.090, 0.055), lambda a, b: 0.0005 + 0.004 * max(0.0, abs(a) - 0.75) ** 2 * 16 * max(0.0, abs(b) - 0.5) + 0.0006 * (1 + math.sin(5 * a)))
    for side in (-1, 1):  # two pins hold it
        s["brass"].turned((NEWS[0] + 0.049, NEWS[1] + side * 0.083, 0.001), [(0.0045, 0), (0.0045, 0.002), (0.002, 0.0035), (0, 0.0035)], sides=16)
    x, y, high, wide = CLOCK
    s["dark steel"].turned((x, y, 0), [(wide, 0), (wide, high - 0.005), (wide - 0.002, high), (wide - 0.0045, high), (wide - 0.005, high - 0.004), (0, high - 0.004)], sides=48)
    s["glass"] = Shape(1.0)
    s["glass"].turned((x, y, high - 0.0005), [(wide - 0.004, 0), (0, 0.0008)], sides=40)
    d.disc(world, "dial", printed.dial(), (x, y, high - 0.0036), wide - 0.005)
    for name, long, thick, up in (("hour hand", 0.015, 0.0016, 0.0028), ("minute hand", 0.024, 0.0011, 0.0020)):
        hand = d.fresh("black")
        between(hand["black"], (-0.005, -thick, 0), (long, thick, 0.0005), soft=0.0002)
        body = world.add_body(name=name, pos=(x, y, high - up))
        d.hang(body, hand)
    x, y, wide, high, deep = lay.HORN
    low = high - 0.016 - deep - 0.003
    s["metal"].turned((x, y, 0), [(wide + 0.008, 0), (wide + 0.008, low - 0.003), (wide + 0.005, low), (0, low)], sides=40)
    button = d.fresh("brass", "dark steel")
    button["brass"].turned((0, 0, high - 0.016), [(wide, 0), (wide, 0.011), (wide - 0.003, 0.0150), (wide - 0.009, 0.016), (0, 0.016)], sides=40)
    button["dark steel"].turned((0, 0, high - 0.032), [(0.008, 0), (0.008, 0.016), (0, 0.016)], sides=20)
    d.hang(d.spec.body("horn"), button)
    d.sheet(world, "horn label", printed.label("NEXT", 30, 9, tall=5.0), (x - wide - 0.018, y, 0.0006), (0.015, 0.0045))
    x0, x1, y0, y1, high = PRINTER
    between(s["metal"], (x0, y0, 0.0), (x1, y1 - 0.010, high), soft=0.006)
    between(s["plate"], (x0 + 0.004, y1 - 0.010, 0.0), (x1 - 0.004, y1, 0.030), soft=0.002)
    between(s["black"], (x0 + 0.006, y1 - 0.0105, 0.030), (x1 - 0.006, y1 - 0.0090, 0.040), soft=0.0005)
    for a in (x0 + 0.008, x1 - 0.008):
        s["steel"].turned((a, y0 + 0.012, high), [(0.004, 0), (0.003, 0.002), (0, 0.0024)], sides=14)
    d.sheet(world, "printer label", printed.label("CITATIONS", 44, 10, tall=5.0), ((x0 + x1) / 2 - 0.004, (y0 + y1) / 2 - 0.006, high + 0.0004), (0.022, 0.005))
    d.hang(world, s)
    for k in range(SLIPS):
        slip = world.add_body(name=f"citation {k}", pos=people.GONE)
        d.leaf(slip, f"citation slip {k}", d.print(printed.citation(k + 1, penalty(k + 1))[::2, ::2]), (0, 0, 0), (0.033, 0.0217), lambda a, b: 0.0004 + 0.0035 * max(0.0, b) ** 3, rows=7, columns=5)


def page_high(out, low, high):
    """The upper side of an open book, `out` from the fold (0) to the edge (1). It rises steeply from the fold, lies flat, and falls a little to the edge."""
    rise = min(1.0, out / 0.16)
    return low + (high - low) * (0.45 + 0.55 * math.sin(math.pi / 2 * rise) - 0.22 * max(0.0, (out - 0.86) / 0.14) ** 2)


def booklet(s, half, low, high, middle=(0.0, 0.0)):
    """The covers and the leaves of an open book without its upper pages. `half` is half its height along x and the width of one page along y."""
    hx, hy = half
    cx, cy = middle
    outline = []
    for px, py, begin in ((hx, hy, 0), (-hx, hy, 1), (-hx, -hy, 2), (hx, -hy, 3)):  # four round corners
        r = 0.0035
        for k in range(5):
            t = math.pi / 2 * (begin + k / 4)
            outline.append((cx + px - math.copysign(r, px) + r * math.cos(t), cy + py - math.copysign(r, py) + r * math.sin(t)))
    thick = min(0.0014, 0.25 * (high - low))
    s["cover"].face([(x, y, low + thick) for x, y in outline])
    s["cover"].face([(x, y, low) for x, y in outline[::-1]])
    for (x, y), (u, v) in zip(outline, outline[1:] + outline[:1]):
        s["cover"].face([(x, y, low), (u, v, low), (u, v, low + thick), (x, y, low + thick)])
    leaves = 6
    for side in (-1, 1):  # the cut edges of the leaves, each a little shorter than the one below
        for k in range(leaves):
            z0, z1 = (low + thick + (page_high(1.0, low, high) - 0.0002 - low - thick) * (k + n) / leaves for n in (0, 1))
            y = hy - 0.0012 - 0.00022 * k - 0.0002 * (k % 2)
            x = hx - 0.0012 - 0.0001 * (k % 2)
            shade = s["paper"]
            shade.face([(cx - side * x, cy + side * y, z0), (cx + side * x, cy + side * y, z0), (cx + side * x, cy + side * y, z1), (cx - side * x, cy + side * y, z1)][::-1])
            shade.face([(cx - x, cy + side * (hy - 0.0012 - 0.00022 * k), z1), (cx + x, cy + side * (hy - 0.0012 - 0.00022 * k), z1), (cx + x, cy + side * (hy - 0.0016 - 0.00022 * k), z1), (cx - x, cy + side * (hy - 0.0016 - 0.00022 * k), z1)][::-side])
    ys = np.linspace(-hy + 0.0012, hy - 0.0012, 41)
    for end in (-1, 1):  # the upper and the lower cut
        x = cx + end * (hx - 0.0012)
        for a, b in zip(ys, ys[1:]):
            za, zb = (page_high(abs(y) / hy, low, high) - 0.0002 for y in (a, b))
            s["paper"].face([(x, cy + a, low + thick), (x, cy + b, low + thick), (x, cy + b, zb), (x, cy + a, za)][::end])


def machine(d):
    """The drawer, and the bar with its two stamps."""
    steel = d.fresh("steel", "plate", "brass")
    near, far, wide = lay.DRAWER
    between(steel["plate"], (near, -wide, 0.0012), (far, wide, lay.PLATE), soft=0.0015, shift=(0.06, 0.06))
    for y in (-wide + 0.003, wide - 0.003):  # a bent edge on both sides, and four screws
        between(steel["plate"], (near, y - 0.003, lay.PLATE - 0.001), (far, y + 0.003, lay.PLATE + 0.006), soft=0.0012, shift=(0.2, 0.1))
    for x in (near + 0.030, far - 0.012):
        for y in (-wide + 0.014, wide - 0.014):
            steel["steel"].turned((x, y, lay.PLATE), [(0.0035, 0), (0.0030, 0.0010), (0, 0.0013)], sides=14)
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
        s = d.fresh(f"{color} wood", "steel", "black", "brass", color)
        wood = s[f"{color} wood"]
        between(s["black"], (-lay.PAD, -lay.PAD, lay.PAD_HIGH), (lay.PAD, lay.PAD, lay.PAD_HIGH + 0.005), soft=0.001)
        between(s[color], (-lay.PAD, -lay.PAD, lay.PAD_HIGH + 0.005), (lay.PAD, lay.PAD, lay.PAD_HIGH + 0.014), soft=0.002)
        between(s["steel"], (-0.006, -0.006, lay.PAD_HIGH + 0.012), (0.006, 0.006, low + 0.01), soft=0.002)
        for i in range(7):  # the spring
            z = lay.PAD_HIGH + 0.017 + 0.0042 * i
            s["steel"].turned((0, 0, z), [(0.0095, 0), (0.0115, 0.0009), (0.0095, 0.0018), (0.0080, 0.0009), (0.0095, 0)], sides=20)
        # a turned wooden handle. Where the fingers hold it, it is as thick as its contact shape
        profile = [(0.0, 0.80), (0.10, 0.98), (0.20, 1.0), (0.66, 1.0), (0.76, 0.94), (0.84, 1.0), (0.93, 0.95), (0.98, 0.70), (1.0, 0.05)]
        rows = []
        for share, k in people.finer(profile, 3):
            ring = []
            for t in 2 * math.pi * np.arange(40) / 40:
                c, e = math.cos(t), math.sin(t)
                ring.append((thick * k * math.copysign(abs(c) ** 0.45, c), width * k * math.copysign(abs(e) ** 0.45, e), low + share * (high - low)))
            rows.append(ring)
        places = [[(0.022 * j / 10, 0.6 * (row[0][2] - low)) for j in range(41)] for row in rows]
        wood.skin(rows, places=places, closed=True)
        s["brass"].turned((0, 0, low - 0.002), [(0.0145, 0), (0.0155, 0.003), (0.0145, 0.007), (0.010, 0.007)], sides=32)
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
    body = d.spec.body("passport")
    s = d.fresh("cover", "paper")
    booklet(s, (hx, hy), -hz, hz)
    d.hang(body, s)
    page = lambda a, b: page_high(abs(a), -hz, hz)
    for turn in turns:
        d.leaf(body, f"passport page {turn}", d.print(printed.passport(plan["travellers"][turn]["passport"])), (0, 0, 0), (hy - 0.0014, hx - 0.0014), page, columns=61, rows=5)
    for color in lay.STAMPS:
        d.sheet(body, f"{color} ink", printed.ink(color, TODAY.isoformat()), (0, 0, -3.0), (lay.PAD, lay.PAD), rough=0.9)
    px, py, pz = lay.PAPER
    body = d.spec.body("paper")
    # a thin sheet that was folded twice and does not lie quite flat. It stays within the 4 mm of its contact shape
    curl = lambda a, b: -pz + 0.0004 + 0.0012 * abs(a) ** 3 * abs(b) ** 2 + 0.0009 * (1 - min(1.0, abs(a) / 0.35)) ** 2 + 0.0006 * (1 - min(1.0, abs(b) / 0.35)) ** 2 + 0.00015 * (1 + math.sin(9 * a + 4 * b))
    under = Shape(1.0)
    under.skin([[(-b * (px - 0.0003) * -1, -a * (py - 0.0003), curl(a, b) - 0.00025) for a in np.linspace(-1, 1, 25)] for b in np.linspace(-1, 1, 13)], flip=True)
    d.hang(body, {"paper": under})
    for turn in turns:
        d.leaf(body, f"second paper {turn}", d.print(printed.second_paper(plan["travellers"][turn]["paper"])), (0, 0, 0), (py - 0.0003, px - 0.0003), curl)


PLACES = {}  # where the compiler put each printed page in its body


def dress(plan, turns=None, surroundings=True, small=None):
    """`turns` names the travellers whose papers will be seen, and without it all are. `small` makes a draft for a computer with little memory: scanned pictures of so many pixels, and the contact shapes of the robot."""
    spec = scene.build(seen=not small)
    spec.stat.extent, spec.stat.center = 3.0, [0.3, 0, 0.2]
    spec.visual.map.znear, spec.visual.map.zfar = 0.006, 20
    for geom in list(spec.geoms):
        if geom.parent.name.startswith("robot/") and geom.classname and (small or geom.classname.name.endswith("visual")):
            geom.contype = geom.conaffinity = 0
            geom.group = 2  # the renderer hides the contact shapes of a draft otherwise
        elif geom.name != "robot/wrist camera":
            spec.delete(geom)
    for name in ("drawer", "bar", "red", "green", "passport", "paper", "horn"):  # the weight is never used, but a body that moves needs one
        body = spec.body(name)
        body.mass, body.inertia, body.explicitinertial = 1.0, [1.0, 1.0, 1.0], True
    for body in spec.bodies:
        if body.name.startswith("robot/"):
            body.explicitinertial = True
    d = Dresser(spec, small)
    lights(spec)
    room(d)
    machine(d)
    papers(d, plan, range(len(plan["travellers"])) if turns is None else turns)
    if surroundings:
        outside(d)
        furnish(d)
        people.dress_people(d)
    else:
        desk_things(d)
    return spec


def show(model, turn, marks, events=(), now=0.0, pace=1.0):
    """Shows the papers of this traveller, the marks of the stamps on the passport, the time of the day, the citations so far, and who stands outside.

    Each mark is a color and a place in meters. `events` and `now` are the trace of the round and its second, and `pace` is that of the robot, see env/rules.py."""
    for paper in ("passport page", "second paper"):
        for k in range(lay.TRAVELLERS):
            page = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, f"{paper} {k}")
            if page >= 0:
                if page not in PLACES:
                    PLACES[page] = model.geom_pos[page].copy()
                model.geom_pos[page] = PLACES[page] - (0, 0, 0 if k == turn else 30.0)
            elif k == turn:
                raise ValueError(f"this view was made without the papers of traveller {turn + 1}")
    for color in lay.STAMPS:
        model.geom_pos[model.geom(f"{color} ink").id] = (0, 0, -30.0)
    for k, (color, x, y) in enumerate(marks):
        model.geom_pos[model.geom(f"{color} ink").id] = (x, y, lay.PASSPORT[2] + 0.0002 + 0.0001 * k)
    first, last = NUMBERS["opens"][1], NUMBERS["closes"][1]
    hour = first + (last - first) * min(1.0, now / (pace * NUMBERS["day"][1]))
    for name, share in (("hour hand", hour / 12), ("minute hand", hour % 1)):  # 12 is away from the robot, and the hands turn to the right
        angle = -2 * math.pi * share
        model.body_quat[model.body(name).id] = (math.cos(angle / 2), 0, 0, math.sin(angle / 2))
    so_far = [e for e in events if e["event"] == "citation" and e["t"] <= now + 1e-3]
    x0, x1, _, y1, _ = PRINTER
    for k in range(SLIPS):  # each slip comes out over the ones before it
        at = people.GONE
        if k < len(so_far):
            out = min(1.0, (now - so_far[k]["t"]) / 0.8)
            at = ((x0 + x1) / 2 + 0.0035 * math.sin(3.1 * k), y1 - 0.020 + out * (0.044 + 0.003 * math.sin(5.3 * k)), 0.0008 + 0.0005 * k + 0.030 * (1 - out))
        model.body_pos[model.body(f"citation {k}").id] = at
        model.body_quat[model.body(f"citation {k}").id] = (math.cos(0.06 * math.sin(7 * k)), 0, 0, math.sin(0.06 * math.sin(7 * k)))
    if mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "person 0") >= 0:
        people.move(model, events, now)

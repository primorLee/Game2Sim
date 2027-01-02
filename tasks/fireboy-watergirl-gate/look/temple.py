"""Dresses a level as the corner of a ruined temple under the open sky. Only pictures use it.

The physics model of env/scene.py stays as it is. dress() builds the same bodies and joints once more, in the same order, throws
away every shape that only contact needs, and hangs the seen shapes onto the same bodies. Nothing in the dressed model has contact,
and nobody steps it. look/view.py copies the joint positions over, so a picture shows the state of the trial and cannot change it.

No shape follows the artwork of the game. Seen shapes follow the contact shapes roughly: some faces of a
pedestal lie 14 mm deeper, and the beam over the gate is decoration.
"""

import math
from pathlib import Path

import mujoco
import numpy as np

from env import layout as lay
from env import scene
from look.get_textures import path_of, wanted
from look.shapes import Shape, gem

DOORS = (1.95, 3.05)  # two arches stand on the back wall, where they hide nothing from any camera
COURSE = 0.20  # height of one row of stones
SKY = "ibl.ktx"  # the light of an open sky that comes with MuJoCo
# dir of the sun, its strength in lux, and the strength of the sky. Own choice, by eye
SUN, SUN_LUX, SKY_LUX, STOPS = (-0.40, 0.50, -0.77), 100000.0, 20000.0, 0.6
TINT = {"wall": (0.92, 0.88, 0.82, 1), "pale wall": (1, 1, 1, 1), "dark wall": (0.74, 0.70, 0.64, 1), "stone": (1, 0.97, 0.91, 1), "ground": (0.80, 0.70, 0.55, 1)}
CALM = {"wall": 0.5}  # how much of the contrast of a surface stays. The dark spots of this one are strong, and they come back every 1.5 m
PAINT = {"red": (0.60, 0.06, 0.035, 1), "blue": (0.03, 0.16, 0.56, 1)}  # darker than in the physics model, because the sun is bright
GLASS = {"red": (0.62, 0.02, 0.03, 1), "blue": (0.02, 0.10, 0.60, 1)}
ENAMEL = {"red": (0.85, 0.13, 0.08, 1), "blue": (0.10, 0.30, 1.0, 1)}  # laid over the stone, so that it looks painted
MADE_OF = {"pale wall": "wall", "dark wall": "wall", "red enamel": "stone", "blue enamel": "stone"}  # the same surface in another color


def materials(spec, scanned):
    """Adds the materials and returns how many meters the picture of each one covers."""
    roles, wide = mujoco.mjtTextureRole, {}
    kinds = {"color": (roles.mjTEXROLE_RGB, mujoco.mjtColorSpace.mjCOLORSPACE_SRGB), "normal": (roles.mjTEXROLE_NORMAL, mujoco.mjtColorSpace.mjCOLORSPACE_LINEAR),
             "arm": (roles.mjTEXROLE_ORM, mujoco.mjtColorSpace.mjCOLORSPACE_LINEAR)}
    plain = {"wall": (0.50, 0.44, 0.35), "floor": (0.47, 0.44, 0.39), "stone": (0.58, 0.48, 0.36), "gate": (0.30, 0.20, 0.12), "ground": (0.60, 0.50, 0.37), "iron": (0.25, 0.17, 0.12)}
    if scanned and not all(path_of(s, kind).is_file() for s, about in wanted().items() for kind in about["files"]):
        raise SystemExit("run this first: python look/get_textures.py")
    for surface, about in wanted().items():
        wide[surface] = about["wide_m"]
        if scanned:
            from PIL import Image

            for kind, (_, space) in kinds.items():
                picture = np.asarray(Image.open(path_of(surface, kind)).convert("RGB"))
                if kind == "color" and surface in CALM:
                    middle = picture.mean(axis=(0, 1))
                    picture = (middle + CALM[surface] * (picture - middle)).astype(np.uint8)
                texture = spec.add_texture(name=f"{surface} {kind}", type=mujoco.mjtTexture.mjTEXTURE_2D, colorspace=space,
                                           width=picture.shape[1], height=picture.shape[0], nchannel=3)
                texture.data = picture.tobytes()
    tint = {**dict.fromkeys(wide, (1, 1, 1, 1)), **TINT, **{f"{colour} enamel": ENAMEL[colour] for colour in lay.COLOURS}}
    for name, rgba in tint.items():
        surface = MADE_OF.get(name, name)
        wide[name] = wide[surface]
        material = spec.add_material(name=name, rgba=rgba if scanned else (*np.multiply(plain[surface], rgba[:3]), 1), roughness=1.0, metallic=1.0 if scanned else 0.0)
        if scanned:
            for kind, (role, _) in kinds.items():
                material.textures[int(role)] = f"{surface} {kind}"
    spec.add_material(name="brass", rgba=(0.86, 0.60, 0.13, 1), metallic=0.35, roughness=0.38)
    spec.add_material(name="bronze", rgba=(0.42, 0.29, 0.13, 1), metallic=0.8, roughness=0.5)
    for colour in lay.COLOURS:
        spec.add_material(name=f"{colour} paint", rgba=PAINT[colour], metallic=0.0, roughness=0.45)
        spec.add_material(name=f"{colour} glass", rgba=GLASS[colour], metallic=0.0, roughness=0.06)
    return wide


def sky(spec):
    """One sun and one sky. Nothing else gives light."""
    for light in list(spec.lights):
        spec.delete(light)
    spec.add_texture(name="sky", type=mujoco.mjtTexture.mjTEXTURE_SKYBOX, builtin=mujoco.mjtBuiltin.mjBUILTIN_GRADIENT,
                     rgb1=[0.16, 0.40, 0.85], rgb2=[0.84, 0.88, 0.92], width=256, height=256)
    spec.worldbody.add_light(name="sun", type=mujoco.mjtLightType.mjLIGHT_DIRECTIONAL, pos=[-4, -5, 8], dir=SUN, diffuse=[1.0, 0.90, 0.76], intensity=SUN_LUX, castshadow=True, bulbradius=0.01)
    place = Path(mujoco.__file__).parent / "assets" / SKY
    cube = spec.add_texture(name="sky light", type=mujoco.mjtTexture.mjTEXTURE_2D)
    cube.file, cube.content_type = str(place), "image/ktx"
    spec.worldbody.add_light(name="sky light", type=mujoco.mjtLightType.mjLIGHT_IMAGE, texture="sky light", diffuse=[0.85, 0.93, 1.0], intensity=SKY_LUX)
    words = {"filament.cg.tone_mapping": "aces"}
    numbers = {"filament.ao.enabled": [1], "filament.cg.exposure": [STOPS], "filament.vignette.enabled": [0]}
    for name, text in words.items():
        spec.add_text(name=name, data=text)
    for name, data in numbers.items():
        spec.add_numeric(name=name, data=data, size=len(data))


def split(dice, a, b, mean):
    """Cuts a length into stones that are not all as wide."""
    count = max(1, round((b - a) / mean))
    cuts = np.linspace(a, b, count + 1)
    cuts[1:-1] += dice.uniform(-0.22, 0.22, count - 1) * (b - a) / count
    return list(zip(cuts, cuts[1:]))


def masonry(shapes, dice, along, across, thick, a, b, top, course=COURSE, mean=0.5, ragged=0.0):
    """A wall of cut stones. `along` is 0 for a wall along x and 1 along y, and `across` is where its middle stands.

    `shapes` are three of them, for stones of three shades. `top` is a height, or a function that gives the height of the ruin at a place along the wall.
    """
    high = top if callable(top) else lambda _: top
    rows = math.ceil(max(high(p) for p in np.linspace(a, b, 40)) / course - 1e-6)
    for row in range(rows):
        for begin, end in split(dice, a, b, mean):
            if (row + 0.5) * course > high((begin + end) / 2):
                continue
            back = dice.uniform(0, 0.004) + (ragged * dice.uniform(0, 1))
            middle, half = [0.0, 0.0, (row + 0.5) * course], [0.0, 0.0, course / 2 - 0.0015]
            middle[along], middle[1 - along] = (begin + end) / 2, across
            half[along], half[1 - along] = (end - begin) / 2 - 0.002, thick / 2 - back
            shapes[int(dice.choice(3, p=(0.5, 0.3, 0.2)))].block(middle, half, soft=dice.uniform(0.006, 0.014), shift=dice.uniform(0, 3, 2))


def pedestal(stone, x, y, side, high, dice):
    """A carved post that fills the square post of the contact shape."""
    half, shift = side / 2, dice.uniform(0, 3, 2)
    for low, top, inset in ((0, 0.045, 0), (0.045, 0.060, 0.007), (0.060, high - 0.055, 0.014), (high - 0.055, high - 0.040, 0.007), (high - 0.040, high, 0)):
        stone.block((x, y, (low + top) / 2), (half - inset, half - inset, (top - low) / 2), soft=0.004, shift=shift)


def column(shape, x, y, high, dice, r=0.24, broken=True):
    shape.block((x, y, 0.09), (r + 0.11, r + 0.11, 0.09), soft=0.015, shift=dice.uniform(0, 3, 2))
    shape.turned((x, y, 0.18), [(r + 0.08, 0), (r + 0.10, 0.03), (r + 0.10, 0.06), (r + 0.06, 0.09), (r + 0.02, 0.10)], sides=48)
    at = 0.28
    while at < high:  # drums that no longer sit quite straight
        drum = min(dice.uniform(0.5, 0.7), high - at)
        if drum < 0.1:
            break
        off = dice.uniform(-0.012, 0.012, 2)
        shape.turned((x + off[0], y + off[1], at), [(0, 0), (r - 0.01, 0), (r, 0.01), (r, drum - 0.014), (r - 0.01, drum - 0.004), (0, drum - 0.004)], sides=96, flutes=16, deep=0.09)
        at += drum
    if not broken:
        shape.turned((x, y, at), [(r, 0), (r + 0.10, 0.10), (r + 0.12, 0.13), (0, 0.13)], sides=48)
        shape.block((x, y, at + 0.19), (r + 0.14, r + 0.14, 0.06), soft=0.012)


def temple(shapes, plan, dice):
    """Everything that never moves."""
    wall, floor, stone, ground, iron, bronze = (shapes[k] for k in ("wall", "floor", "stone", "ground", "iron", "bronze"))
    hx, hy = lay.HALF_X, lay.HALF_Y
    floor.face([(-hx - 0.1, -hy - 0.1, 0), (hx + 0.1, -hy - 0.1, 0), (hx + 0.1, hy + 0.1, 0), (-hx - 0.1, hy + 0.1, 0)])
    desert(ground, dice)
    drifts(ground, dice)
    stones = [shapes[k] for k in ("wall", "pale wall", "dark wall")]

    # Outer walls. The side of the viewer and both ends stay as low as the contact shape, and the back wall still stands higher in places
    bumps = dice.uniform(0, 6.28, 3)
    ruin = lambda x: 0.4 + (min(abs(x - d) for d in DOORS) > 0.60) * max(0.0, 0.75 + 0.55 * math.sin(1.1 * x + bumps[0]) + 0.35 * math.sin(2.7 * x + bumps[1]))
    masonry(stones, dice, 0, hy + 0.1, 0.20, -hx - 0.2, hx + 0.2, ruin, ragged=0.004)
    masonry(stones, dice, 0, -hy - 0.1, 0.20, -hx - 0.2, hx + 0.2, 0.4, ragged=0.004)
    for side in (-1, 1):
        masonry(stones, dice, 1, side * (hx + 0.1), 0.20, -hy, hy, 0.4, ragged=0.004)

    # The wall between the rooms, with a coping, and the frame of the gate
    low, top = plan["gate_y"] - lay.GATE_WIDE / 2, plan["gate_y"] + lay.GATE_WIDE / 2
    jamb, thick = 0.13, lay.WALL / 2
    for a, b in ((-hy, low - jamb), (top + jamb, hy)):
        masonry(stones, dice, 1, 0.0, lay.WALL, a, b, lay.WALL_HIGH, course=lay.WALL_HIGH / 7, mean=0.45)
        for begin, end in split(dice, a, b, 0.6):
            stone.block((0, (begin + end) / 2, lay.WALL_HIGH + 0.03), (thick + 0.025, (end - begin) / 2 - 0.002, 0.03), soft=0.012, shift=dice.uniform(0, 3, 2))
    for y in (low - jamb / 2, top + jamb / 2):
        stone.block((0, y, 0.09), (thick + 0.04, jamb / 2, 0.09), soft=0.008, shift=dice.uniform(0, 3, 2))
        stone.block((0, y, (0.18 + lay.WALL_HIGH) / 2), (thick + 0.025, jamb / 2, (lay.WALL_HIGH - 0.18) / 2), soft=0.010, shift=dice.uniform(0, 3, 2))
    stone.block((0, plan["gate_y"], lay.WALL_HIGH + 0.09), (thick + 0.03, lay.GATE_WIDE / 2 + jamb + 0.03, 0.09), soft=0.014, shift=dice.uniform(0, 3, 2))
    iron.block((0, plan["gate_y"], 0.001), (lay.GATE_THICK / 2 + 0.008, lay.GATE_WIDE / 2, 0.0015), soft=0.0005)  # the rail in the floor

    for x, y, _ in plan["buttons"].values():
        pedestal(stone, x, y, lay.STAND, lay.STAND_HIGH, dice)
        iron.turned((x, y, lay.STAND_HIGH), [(0.054, 0), (0.066, 0), (0.066, 0.012), (0.063, 0.015), (0.054, 0.015), (0.054, 0)], sides=48)
    for name, (x, y, _) in plan["gems"].items():
        pedestal(stone, x, y, lay.POST, lay.POST_HIGH, dice)
        shapes[f"{name.split('_')[0]} enamel"].turned((x, y, lay.POST_HIGH), [(lay.POST / 2 - 0.01, 0), (lay.POST / 2 - 0.011, 0.001), (0, 0.001)], sides=48)

    # Each exit is a colored slab in a frame of bronze
    half = lay.EXIT / 2
    for robot, (x, y) in plan["exits"].items():
        shapes[f"{robot} enamel"].block((x, y, 0.0), (half - 0.03, half - 0.03, 0.002), soft=0.001)
        for side in (-1, 1):
            bronze.block((x, y + side * (half - 0.015), 0.0), (half, 0.013, 0.003), soft=0.001)
            bronze.block((x + side * (half - 0.015), y, 0.0), (0.013, half - 0.03, 0.003), soft=0.001)

    for x in DOORS:
        arch(stone, x, hy + 0.10, dice)

    # Outside: columns, fallen drums, and rubble. Inside there is only sand and grit along the foot of the walls
    for x in (-3.4, -1.7, 0.1, 1.8, 3.5):
        column(stone, x + dice.uniform(-0.1, 0.1), hy + 1.15, dice.uniform(0.9, 2.9), dice, broken=dice.random() < 0.7)
    for side in (-1, 1):
        for y in (-1.6, 0.9):
            column(stone, side * (hx + 1.25), y + dice.uniform(-0.2, 0.2), dice.uniform(0.5, 1.6), dice)
    for _ in range(150):
        x, y = dice.uniform(-hx - 2.6, hx + 2.6), dice.uniform(-hy - 1.2, hy + 2.6)
        size = 0.03 + 0.17 * dice.random() ** 4
        if max(abs(x) - hx, abs(y) - hy) > 0.25 + size:
            (stone if dice.random() < 0.6 else wall).stone((x, y, 0.3 * size), size, dice)
    for _ in range(160):
        along, off, size = dice.uniform(-1, 1), dice.uniform(0.004, 0.05), dice.uniform(0.003, 0.010)
        x, y = [(along * hx, dice.choice((-1, 1)) * (hy - off)), (dice.choice((-1, 1)) * (hx - off), along * hy)][int(dice.integers(2))]
        stone.stone((x, y, 0.3 * size), size, dice)


def desert(ground, dice):
    """Sand around the temple. It is flat near the walls and turns into dunes farther away."""
    steps = np.sinh(np.linspace(-3.6, 3.6, 73)) * 4.4  # fine in the middle and coarse far away
    waves = [(dice.uniform(0.05, 0.28), dice.uniform(0, 6.28), dice.uniform(0, 6.28)) for _ in range(7)]

    def high(x, y):
        away = np.clip((np.hypot(max(abs(x) - 4.0, 0), max(abs(y) - 2.6, 0)) - 2.0) / 16.0, 0, 1)
        wave = sum(math.sin(k * (x * math.cos(a) + y * math.sin(a)) + b) / (1 + 8 * k) for k, a, b in waves)
        return -0.01 + away**2 * (3 - 2 * away) * (1.1 + 1.3 * wave)

    sheet(ground, steps, steps, high)


def drifts(ground, dice):
    """Sand that the wind left along the walls. It is thin enough that no wheel would notice it."""
    hx, hy = lay.HALF_X, lay.HALF_Y
    waves = dice.uniform(0, 6.28, 4)

    def high(x, y):
        near = min(hx - abs(x), hy - abs(y), abs(x) - lay.WALL / 2 if abs(x) < 1 else 9)
        reach = 0.16 + 0.09 * math.sin(2.1 * x + waves[0]) + 0.08 * math.sin(3.3 * y + waves[1]) + 0.05 * math.sin(7 * (x + y) + waves[2]) + 0.02 * math.sin(23 * x - 17 * y + waves[3]) + 0.015 * math.sin(41 * y + 29 * x)
        return -0.004 + 0.022 * max(0.0, 1 - near / max(0.03, reach))

    sheet(ground, np.linspace(-hx, hx, 191), np.linspace(-hy, hy, 121), high, low=-0.0039)


def sheet(shape, xs, ys, high, low=-9.0):
    """A bent surface over a grid, with soft normals. Cells that lie below `low` on all corners are left out."""
    z = np.array([[high(x, y) for y in ys] for x in xs])
    down_x, down_y = np.gradient(z, xs, ys)
    normals = np.dstack([-down_x, -down_y, np.ones_like(z)])
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            ring = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if max(z[k] for k in ring) > low:
                shape.face([(xs[a], ys[b], z[a, b]) for a, b in ring], [normals[k] for k in ring], [(xs[a], ys[b]) for a, b in ring])


def arch(stone, x, y, dice):
    """An old doorway on a wall along x, made of two posts and a ring of wedge stones. It stands out of the reach of the robots."""
    wide, spring, deep = 0.36, 1.05, 0.11
    for side in (-1, 1):
        stone.block((x + side * (wide + 0.08), y, 0.71), (0.08, deep, 0.31), soft=0.012, shift=dice.uniform(0, 3, 2))
        stone.block((x + side * (wide + 0.08), y, spring), (0.10, deep + 0.02, 0.035), soft=0.010, shift=dice.uniform(0, 3, 2))
    count, rise = 9, spring + 0.035
    for i in range(count):
        a, b = (math.pi * (i + k) / count for k in (0.012, 0.988))
        ring = [(r * math.cos(t), r * math.sin(t)) for r, t in ((wide, a), (wide + 0.17, a), (wide + 0.17, b), (wide, b))]
        front, back = [[(x + p, y + s * deep, rise + q) for p, q in ring] for s in (-1, 1)]
        shift = tuple(dice.uniform(0, 3, 2))
        stone.face(front, shift=shift)
        stone.face(back[::-1], shift=shift)
        for j in range(4):
            k = (j + 1) % 4
            stone.face([front[j], back[j], back[k], front[k]], shift=shift)


def gate_leaf(wood, iron):
    """Planks with two bands of iron, as large as the panel of the contact shape."""
    half, high, planks = lay.GATE_WIDE / 2, lay.WALL_HIGH / 2 - 0.01, 6
    for i in range(planks):
        y = -half + (i + 0.5) * 2 * half / planks
        wood.block((0, y, 0), (lay.GATE_THICK / 2 - 0.006, half / planks - 0.0015, high), soft=0.004, shift=(0.37 * i, 0.21 * i))
    for z in (-0.55, 0.0, 0.55):
        iron.block((0, 0, z), (lay.GATE_THICK / 2, half - 0.004, 0.035), soft=0.003, shift=(z, 0))
        for i in range(planks):
            for side in (-1, 1):
                iron.block((side * (lay.GATE_THICK / 2), -half + (i + 0.5) * 2 * half / planks, z), (0.004, 0.009, 0.009), soft=0.003)


def tray(wood, bronze, paint):
    """The bin on a robot, as a box of old planks with corners of bronze. One band in the color of the robot tells whose it is."""
    (hx, hy), low, top, x = scene.BIN_HALF, scene.BIN_LOW, scene.BIN_TOP, scene.BIN_X
    rows = np.linspace(low - 0.003, top, 4)
    for row, (a, b) in enumerate(zip(rows, rows[1:])):
        for side in (-1, 1):
            wood.block((x + side * (hx + 0.001), 0, (a + b) / 2), (0.004, hy + 0.005, (b - a) / 2 - 0.0005), soft=0.0015, shift=(0.3 * row, 0.13 * row + 0.5 * side))
            wood.block((x, side * (hy + 0.001), (a + b) / 2), (hx - 0.003, 0.004, (b - a) / 2 - 0.0005), soft=0.0015, shift=(0.2 * row, 0.17 * row + 0.5 * side))
    for i in range(3):
        wide = 2 * hx / 3
        wood.block((x - hx + (i + 0.5) * wide, 0, low), (wide / 2 - 0.0005, hy - 0.003, 0.003), soft=0.001, shift=(0.4 * i, 0.1))
    middle, half = rows[2] + 0.5 * (top - rows[2]), 0.008
    for side in (-1, 1):
        paint.block((x + side * (hx + 0.0055), 0, middle), (0.0015, hy + 0.007, half), soft=0.0005)
        paint.block((x, side * (hy + 0.0055), middle), (hx + 0.005, 0.0015, half), soft=0.0005)
        for end in (-1, 1):
            bronze.block((x + side * (hx + 0.0045), end * (hy + 0.0045), (low + top) / 2), (0.0035, 0.0035, (top - low) / 2 + 0.004), soft=0.001)


def dress(plan, scanned=True):
    """The seen model of a layout, as an MjSpec. Without the scanned surfaces it has plain colors."""
    spec = scene.build(plan)
    spec.modelname = "temple"
    spec.stat.extent, spec.stat.center = 8.0, [0, 0, 0.5]  # the near and far limits of the cameras hang on this, and the desert would make it large
    spec.visual.map.zfar = 60
    painted = []
    for geom in list(spec.geoms):  # also the contact shapes of the robots, which have a group of their own
        seen = (geom.name.count("/") or geom.parent.name.count("/")) and geom.classname and "visual" in geom.classname.name
        if not seen:
            spec.delete(geom)
        else:
            geom.contype = geom.conaffinity = 0
            for colour, paint in scene.PAINT.items():
                if np.allclose(geom.rgba, paint):
                    painted.append((geom, colour))
    for name in ["gate", "near button", "far button", *plan["gems"]]:  # the weight is never used, but a body that moves needs one
        body = spec.body(name)
        body.mass, body.inertia, body.explicitinertial = 1.0, [1.0, 1.0, 1.0], True
    wide = materials(spec, scanned)
    for geom, colour in painted:
        geom.material, geom.rgba = f"{colour} paint", PAINT[colour]
    sky(spec)
    dice = np.random.default_rng(int(1000 * (plan["gate_y"] + 1)))  # the stones belong to the layout

    def hang(body, shapes):
        for material, shape in shapes.items():
            if shape.faces:
                name = f"{body.name or 'temple'} {material}"
                shape.add_to(spec, name)
                body.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_MESH, meshname=name, material=material, contype=0, conaffinity=0, mass=0)

    fresh = lambda *names: {name: Shape(wide.get(name, 1.0)) for name in names}
    still = fresh("wall", "pale wall", "dark wall", "floor", "stone", "ground", "iron", "bronze", "red enamel", "blue enamel")
    temple(still, plan, dice)
    hang(spec.worldbody, still)
    leaf = fresh("gate", "iron")
    gate_leaf(leaf["gate"], leaf["iron"])
    hang(spec.body("gate"), leaf)
    for name in ("near button", "far button"):
        cap = fresh("brass", "iron")
        r = scene.CAP_R
        cap["brass"].turned((0, 0, 0), [(0, -0.01), (r, -0.01), (r, 0.006), (r - 0.004, 0.01), (0, 0.01)], sides=64)
        cap["iron"].turned((0, 0, -0.06), [(0, 0), (0.02, 0), (0.02, 0.05), (0, 0.05)], sides=24)
        hang(spec.body(name), cap)
    for colour in lay.COLOURS:
        box = fresh("gate", "bronze", f"{colour} paint")
        tray(*box.values())
        hang(spec.body(f"{colour}/base_link"), box)
    for name in plan["gems"]:
        hang(spec.body(name), {f"{name.split('_')[0]} glass": gem(scene.GEM)})
    return spec

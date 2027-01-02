"""Dresses the level as a workshop: the bomb on its turntable on a low table, tools around it, and the room. Only pictures use it.

dress() builds the bodies and joints of env/scene.py once more, throws away every shape that only contact needs, and hangs the seen shapes onto the same bodies.
Nothing in the dressed model has contact, and nobody steps it. look/bomb.py makes the bomb itself.
"""

import math
import os
from pathlib import Path

import mujoco
import numpy as np

from env import arms
from env import layout as lay
from env import scene
from env.manual import KEYS, MEMORY, STRIP
from look import bomb as seen
from look.get_assets import PLACE, wanted
from look.props import Prop
from look.shapes import Shape

LIGHT = os.environ.get("G2S_LIGHT") == "1"  # a quick look with little memory: the robot in its contact shapes, and only what stands on the table
MOST = int(os.environ.get("G2S_PICTURE", "1024"))  # pixels along the side of the picture of a surface. Smaller needs less memory
FLOOR = lay.FLOOR
ROOM = (-1.9, 1.75, -2.0, 2.0, 2.15)  # the walls, and the ceiling
MAT = (0.625, -0.015, 0.390, 0.470)  # the middle and half the size of the mat
# color, metallic, roughness
PLAIN = {"steel": ((0.56, 0.56, 0.55, 1), 1.0, 0.32), "dull steel": ((0.34, 0.34, 0.35, 1), 1.0, 0.50), "brass": ((0.62, 0.44, 0.17, 1), 1.0, 0.38), "copper": ((0.72, 0.33, 0.16, 1), 1.0, 0.35), "black": ((0.018, 0.018, 0.020, 1), 0.0, 0.42),
         "ivory": ((0.72, 0.67, 0.55, 1), 0.0, 0.40), "rubber red": ((0.46, 0.03, 0.02, 1), 0.0, 0.50), "rubber yellow": ((0.72, 0.47, 0.03, 1), 0.0, 0.50), "thread": ((0.60, 0.47, 0.28, 1), 0.0, 0.8), "ceiling": ((0.55, 0.54, 0.51, 1), 0.0, 0.95),
         "glass black": ((0.006, 0.006, 0.007, 1), 0.0, 0.10), "dark lens": ((0.035, 0.040, 0.038, 1), 0.0, 0.16), "dark red": ((0.050, 0.006, 0.005, 1), 0.0, 0.4), "dark green": ((0.030, 0.018, 0.006, 1), 0.0, 0.4), "battery": ((0.05, 0.07, 0.09, 1), 0.3, 0.35),
         **{f"wire {c}": (rgba, 0.0, 0.38) for c, rgba in scene.COLORS.items()}, **{f"button {c}": (rgba, 0.0, 0.34) for c, rgba in scene.COLORS.items()}}
SHINE = {"lit red": (255, 0, 0), "lit green": (0, 235, 30), "lit amber": (255, 130, 0), "lit white": (255, 240, 205), "lit blue": (0, 40, 255), "lit yellow": (255, 190, 0)}  # what gives light
# the scan, a tint, how much of its color stays, and how bright its gray is
SURFACE = {"casing": ("metal", (0.60, 0.62, 0.64, 1), 0.0, 104), "module": ("metal", (0.90, 0.90, 0.87, 1), 0.0, 132), "dark metal": ("metal", (0.36, 0.37, 0.39, 1), 0.0, 96), "olive": ("metal", (1, 1, 1, 1), 1.0, 0), "gray paint": ("metal", (0.66, 0.70, 0.66, 1), 0.0, 118),
           "wood": ("wood", (0.95, 0.86, 0.72, 1), 1.0, 0), "block": ("wood", (0.46, 0.33, 0.22, 1), 1.0, 0), "leather": ("leather", (0.92, 0.86, 0.80, 1), 1.0, 0), "wall": ("wall", (0.86, 0.87, 0.82, 1), 1.0, 0), "lower wall": ("wall", (0.34, 0.47, 0.44, 1), 1.0, 0), "floor": ("floor", (0.70, 0.70, 0.70, 1), 1.0, 0)}
EXPOSURE = 9.8
GLOW = 0.01  # how much light a lit thing gives. With more, its color turns white
# things that stand on the floor, on shelves, or hang: x, y, z, heading, in meters and degrees
AROUND = {"worn_metal_rack": (1.42, 0.62, FLOOR, -90), "metal_tool_chest": (1.46, -0.72, FLOOR, -90), "metal_toolbox": (1.40, 0.90, 0.555, -100), "vintage_radio_transceiver": (1.43, 0.42, 0.555, -84), "plastic_crate_01": (1.42, 0.86, 1.03, -4), "ammo_box": (1.38, 0.46, 1.03, 75),
          "wall_clock": (1.749, -0.15, 1.35, -90), "mounted_fluorescent_lights": (0.35, 0.0, ROOM[4], 90)}


def materials(spec):
    from PIL import Image

    roles, spaces, wide = mujoco.mjtTextureRole, mujoco.mjtColorSpace, {}
    kinds = {"color": (roles.mjTEXROLE_RGB, spaces.mjCOLORSPACE_SRGB), "normal": (roles.mjTEXROLE_NORMAL, spaces.mjCOLORSPACE_LINEAR), "arm": (roles.mjTEXROLE_ORM, spaces.mjCOLORSPACE_LINEAR)}
    about, loaded = wanted()["surfaces"], set()
    for name, (scan, tint, color, gray) in SURFACE.items():
        wide[name] = about[scan]["wide_m"]
        material = spec.add_material(name=name, rgba=tint, roughness=1.0, metallic=1.0)
        for kind, (role, space) in kinds.items():
            texture = f"{scan} {kind}" if kind != "color" or color == 1.0 else f"{name} {kind}"
            if texture not in loaded:
                loaded.add(texture)
                picture = Image.open(PLACE / "surfaces" / f"{scan}_{kind}.jpg").convert("RGB")
                if max(picture.size) > MOST:
                    picture = picture.resize((MOST, MOST), Image.LANCZOS)
                picture = np.asarray(picture, float)
                if kind == "color" and color < 1.0:  # the same scratches on a coat of gray paint
                    plain = picture.mean(axis=2, keepdims=True)
                    picture = (gray + 1.3 * (plain - plain.mean())) * np.ones(3)
                added = spec.add_texture(name=texture, type=mujoco.mjtTexture.mjTEXTURE_2D, colorspace=space, width=picture.shape[1], height=picture.shape[0], nchannel=3)
                added.data = np.clip(picture, 0, 255).astype(np.uint8).tobytes()
            material.textures[int(role)] = texture
    for name, (rgba, metallic, roughness) in PLAIN.items():
        spec.add_material(name=name, rgba=rgba, metallic=metallic, roughness=roughness)
    for name, color in SHINE.items():  # the renderer takes the color of a light only from a picture, and gives white light otherwise
        added = spec.add_texture(name=name, type=mujoco.mjtTexture.mjTEXTURE_2D, colorspace=spaces.mjCOLORSPACE_SRGB, width=4, height=4, nchannel=3)
        added.data = bytes(color) * 16
        material = spec.add_material(name=name, rgba=(0.02, 0.02, 0.02, 1), emission=GLOW, roughness=0.4)
        material.textures[int(roles.mjTEXROLE_EMISSIVE)] = name
    return wide


def light(spec):
    """Strip lights under the ceiling, the lamp on the table, and what the walls throw back."""
    for old in list(spec.lights):
        spec.delete(old)
    add, kinds = spec.worldbody.add_light, mujoco.mjtLightType
    for k, (x, y) in enumerate(((0.35, -0.55), (0.35, 0.55))):
        add(name=f"strip {k}", type=kinds.mjLIGHT_SPOT, pos=[x, y, ROOM[4] - 0.10], dir=[0.08, 0, -1], diffuse=[1.0, 0.975, 0.93], intensity=430.0, cutoff=78, exponent=1, castshadow=True, bulbradius=0.05, range=9)
    head, way = lamp_head()
    add(name="lamp", type=kinds.mjLIGHT_SPOT, pos=head, dir=way, diffuse=[1.0, 0.80, 0.56], intensity=80.0, cutoff=52, exponent=2, castshadow=True, bulbradius=0.03, range=4)
    cube = spec.add_texture(name="air", type=mujoco.mjtTexture.mjTEXTURE_2D)
    cube.file, cube.content_type = str(Path(mujoco.__file__).parent / "assets" / "ibl.ktx"), "image/ktx"
    add(name="air", type=kinds.mjLIGHT_IMAGE, texture="air", diffuse=[1.0, 0.95, 0.88], intensity=70.0)
    spec.add_text(name="filament.cg.tone_mapping", data="pbr_neutral")  # all the others turned gray and green paint pink
    for name, value in {"filament.ao.enabled": 1, "filament.cg.exposure": EXPOSURE, "filament.vignette.enabled": 0}.items():
        spec.add_numeric(name=name, data=[value], size=1)


def lamp_head():
    """Where the bulb of the lamp on the table is, and where it points. Taken from the model of the lamp."""
    x, y, turn, _, _ = lay.THINGS["desk_lamp_arm_01"]
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    a, b, h = Prop("desk_lamp_arm_01").parts[1][0].mean(0)
    head = (x + c * a - s * b, y + s * a + c * b, h - 0.03)
    return head, [0.60 - head[0], 0.0 - head[1], 0.14 - head[2]]


def pages(pen, size):
    """The open manual: the Button on the left page, and Memory on the right one. The rules are those of env/manual.py in our own words and our own table."""
    w, h = size
    paper, ink, light = (233, 226, 206), (38, 34, 32), (150, 30, 24)
    pen.rectangle((0, 0, w, h), fill=paper)
    write = lambda x, y, words, tall, fill=ink, anchor="lm": pen.text((x * w, y * h), words, font=seen.font(tall * h), fill=fill, anchor=anchor)
    for x, head, number in ((0.035, "THE BUTTON", "4"), (0.535, "MEMORY", "5")):
        pen.rectangle((x * w, 0.055 * h, (x + 0.43) * w, 0.135 * h), fill=light)
        write(x + 0.015, 0.096, head, 0.060, paper)
        write(x + 0.415, 0.096, number, 0.050, paper, "rm")
    write(0.045, 0.172, "The first line that fits counts", 0.030, light)
    lines = (("blue, ABORT", "hold"), ("DETONATE, 2+ batteries", "tap"), ("white, CAR is lit", "hold"), ("FRK is lit, 3+ batteries", "tap"), ("yellow", "hold"), ("red, HOLD", "tap"), ("all others", "hold"))
    for k, (line, do) in enumerate(lines):
        write(0.045, 0.222 + 0.055 * k, line, 0.040)
        write(0.462, 0.222 + 0.055 * k, do, 0.044, light, "rm")
        pen.line((0.045 * w, (0.249 + 0.055 * k) * h, 0.462 * w, (0.249 + 0.055 * k) * h), fill=(190, 178, 150), width=2)
    write(0.045, 0.640, "Strip lit: let go when the clock shows a", 0.030, light)
    for k, (color, digit) in enumerate(STRIP.items()):
        x, y = 0.055 + 0.105 * k, 0.69
        pen.rectangle((x * w, y * h, (x + 0.085) * w, (y + 0.10) * h), fill=tuple(round(255 * v**0.45) for v in scene.COLORS[color][:3]), outline=ink, width=2)
        write(x + 0.042, y + 0.165, str(digit), 0.085, anchor="mm")
    say = {"position": "place\n{}", "label": "digit\n{}", "position of": "place\nas in {}", "label of": "digit\nas in {}"}
    x0, y0, dx, dy = 0.60, 0.23, 0.0925, 0.132
    write(x0 - 0.008, y0 - 0.050, "display", 0.032, light, "rm")
    for d in range(1, KEYS + 1):
        write(x0 + dx * (d - 0.5), y0 - 0.045, str(d), 0.058, light, "mm")
    for stage, row in MEMORY.items():
        y = y0 + dy * (stage - 1)
        write(x0 - 0.034, y + dy / 2, str(stage), 0.066, light, "mm")
        for d, (how, number) in row.items():
            x = x0 + dx * (d - 1)
            pen.rectangle((x * w, y * h, (x + dx) * w, (y + dy) * h), fill=(218, 205, 170) if how.endswith(" of") else paper, outline=ink, width=2)
            pen.multiline_text(((x + dx / 2) * w, (y + dy / 2) * h), say[how].format(number), font=seen.font(0.040 * h), fill=ink, anchor="mm", align="center", spacing=2)
    write(0.545, 0.945, "Shaded: as it was pressed in that stage", 0.030)


def manual_shapes(shapes):
    """An open ring binder: a cover of red cloth board, two stacks of paper, and six rings."""
    for s in (-1, 1):
        shapes["rubber red"].block((s * 0.078, 0, 0.0016), (0.0765, 0.112, 0.0016), soft=0.0012)
        shapes["ivory"].block((s * 0.0755, 0, 0.0062), (0.0700, 0.105, 0.0030), soft=0.0008)
    for k in range(6):
        y = -0.085 + 0.034 * k
        shapes["steel"].tube([(0.0085 * math.cos(t), y, 0.0068 + 0.0075 * math.sin(t)) for t in np.linspace(-0.3, math.pi + 0.3, 12)], 0.0009, 8)


def table_shapes(shapes, wheels):
    """The table with its mat, the pillar under an arm that has no wheels, and the camera over the table."""
    wood, steel, gray, mat = shapes["wood"], shapes["dull steel"], shapes["gray paint"], shapes["leather"]
    a, b, c, d, thick = lay.TABLE
    boards = np.linspace(a, b, 5)
    for k, (p, q) in enumerate(zip(boards, boards[1:])):
        wood.block(((p + q) / 2, (c + d) / 2, -thick / 2), ((q - p) / 2 - 0.0006, (d - c) / 2, thick / 2), soft=0.003, shift=(0.137 * k, 0.21 * k))
    for x in (a + 0.04, b - 0.04):
        for y in (c + 0.04, d - 0.04):
            gray.block((x, y, (FLOOR - thick) / 2), (0.032, 0.032, (-thick - FLOOR) / 2), soft=0.004)
    for y in (c + 0.04, d - 0.04):
        gray.block(((a + b) / 2, y, FLOOR + 0.10), ((b - a) / 2 - 0.07, 0.018, 0.018), soft=0.003)
    x, y, half, wide = MAT
    mat.block((x, y, 0.0008), (half, wide, 0.0008), soft=0.0006)
    for s in (-1, 1):  # the seam
        for k in range(round(2 * wide / 0.012) - 2):
            shapes["thread"].block((x + s * (half - 0.010), y - wide + 0.012 * (k + 1.5), 0.0017), (0.0006, 0.0040, 0.0003), soft=0.0002)
        for k in range(round(2 * half / 0.012) - 2):
            shapes["thread"].block((x - half + 0.012 * (k + 1.5), y + s * (wide - 0.010), 0.0017), (0.0040, 0.0006, 0.0003), soft=0.0002)
    if not wheels:
        x, y = lay.FOOT
        gray.block((x, y, FLOOR / 2 - 0.006), (0.10, 0.10, -FLOOR / 2 - 0.006), soft=0.004)
        steel.block((x - 0.02, y, -0.006), (0.125, 0.110, 0.006), soft=0.002)
        steel.block((x, y, FLOOR + 0.008), (0.17, 0.17, 0.008), soft=0.003)
        for s in (-1, 1):
            for t in (-1, 1):
                shapes["steel"].turned((x + s * 0.14, y + t * 0.14, FLOOR + 0.016), [(0.011, 0), (0.011, 0.007), (0.008, 0.009), (0, 0.009)], sides=6)
    # the camera over the table hangs on a rod from the ceiling. It stands behind its own lens, so that it never sees itself
    eye, at = np.array(scene.BENCH_EYE), np.array(scene.BENCH_AT)
    way = (at - eye) / np.linalg.norm(at - eye)
    shapes["black"].tube([eye - 0.012 * way, eye - 0.075 * way], 0.021, 24)
    steel.tube([eye - 0.060 * way, eye - 0.110 * way, (*(eye - 0.120 * way)[:2], eye[2] + 0.20), (*(eye - 0.120 * way)[:2], ROOM[4])], 0.008, 12)
    room(shapes)


def turntable_shapes(shapes):
    steel, dull, yellow, black = shapes["steel"], shapes["dull steel"], shapes["rubber yellow"], shapes["black"]
    r = lay.DISC_R
    dull.turned((0, 0, 0.003), [(0, 0), (r - 0.004, 0), (r, 0.004), (r, lay.DISC_HIGH - 0.003), (r - 0.003, lay.DISC_HIGH), (0, lay.DISC_HIGH)], sides=72)
    for radius in (0.075, 0.125, 0.170):  # turned grooves
        steel.turned((0, 0, 0.003 + lay.DISC_HIGH - 0.0004), [(radius, 0), (radius, 0.0007), (radius - 0.002, 0.0007), (radius - 0.002, 0)], sides=72)
    shapes["casing"].block((0.02, 0, 0.055), (0.05, 0.11, 0.036), soft=0.004)
    for k in range(4):
        angle = (k + 0.5) * math.pi / 2
        c, s = math.cos(angle), math.sin(angle)
        steel.block((0.24 * c, 0.24 * s, 0.011), (0.065, 0.010, 0.004), soft=0.0015, turn=angle)
        x, y, t = lay.POST_R * c, lay.POST_R * s, lay.POST_THICK
        black.turned((x, y, 0.009), [(t + 0.004, 0), (t + 0.004, 0.005), (t, 0.007)], sides=20)
        yellow.turned((x, y, 0.009), [(t, 0.006), (t, lay.POST_HIGH - 0.004), (t - 0.002, lay.POST_HIGH - 0.001), (0, lay.POST_HIGH)], sides=24)
        for z in (0.011, 0.019):
            black.turned((x, y, 0.009 + z), [(t + 0.0002, 0), (t + 0.0002, 0.005)], sides=24)


def stand_shapes(shapes):
    """The same boxes that the cutters touch, as a wooden block with guides of sheet steel."""
    wood, steel = shapes["block"], shapes["dull steel"]
    for s in (-1, 1):
        wood.block((s * 0.0305, 0, 0.035), (0.012, 0.030, 0.035), soft=0.002, shift=(0.1 * s, 0.2))
        wood.block((0, s * 0.0183, 0.035), (0.0186, 0.0118, 0.035), soft=0.001, shift=(0.3, 0.1 * s))
        wood.block((s * 0.0145, 0, 0.020), (0.0042, 0.0065, 0.020), soft=0.0005)
        for turn, along, half in ((("y", s * 0.75), (s * 0.0460, 0), (0.0012, 0.024, 0.012)), (("x", -s * 0.75), (0, s * 0.0165), (0.046, 0.0012, 0.012))):
            begin, (axis, angle) = len(steel.corners), turn
            steel.block((0, 0, 0), half, soft=0.0004)
            tilt(steel, begin, axis, angle, (*along, 0.078))


def tilt(shape, begin, axis, angle, at=(0, 0, 0)):
    """Turns everything that was added since `begin` about an axis, and then moves it."""
    c, s = math.cos(angle), math.sin(angle)
    turn = np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]]}[axis])
    for i in range(begin, len(shape.corners)):
        shape.corners[i], shape.normals[i] = turn @ shape.corners[i] + at, turn @ shape.normals[i]


def cutter_shapes(shapes, s):
    """One half of the cutters: a red grip, the joint, and a blade with a slanted back. s is 1 for the half whose handle is near."""
    steel, red, dull = shapes["steel"], shapes["rubber red"], shapes["dull steel"]
    begin = len(red.corners)
    red.block((0, 0, 0), (0.0042, 0.0062, 0.0420), soft=0.0026)
    for z in (-0.030, -0.018, -0.006, 0.006, 0.018, 0.030):  # ribs for the fingers
        red.block((s * 0.0036, 0, z), (0.0010, 0.0060, 0.0022), soft=0.0009)
    tilt(red, begin, "y", -s * scene.CUTTERS["half angle"], (s * 0.016, 0, 0.067))
    begin = len(steel.corners)
    steel.block((0, 0, 0), (0.0026, 0.0040, 0.0110), soft=0.0010)
    tilt(steel, begin, "y", -s * scene.CUTTERS["half angle"] + s * 0.30, (s * 0.0085, 0, 0.0235))
    steel.block((s * 0.0050, s * 0.0024, 0.011), (0.0085, 0.0026, 0.0088), soft=0.0016)
    tip, (thick, wide, high) = scene.CUTTERS["tips at"], scene.CUTTERS["blade"]
    low, top = -tip - high, -tip + high + 0.004
    for y0, y1, flip in ((-wide, -wide, 0), (wide, wide, 1)):  # the blade is flat where it meets the other one, and slanted behind
        ring = [(-s * 0.0001, y0, low), (-s * 2 * thick, y0, low + 0.001), (-s * 0.0052, y1 * 1.6, top), (-s * 0.0001, y1 * 1.6, top)]
        steel.face(ring if (s > 0) == bool(flip) else ring[::-1])
    for a, b in (((-s * 0.0001, low), (-s * 0.0001, top)), ((-s * 2 * thick, low + 0.001), (-s * 0.0052, top)), ((-s * 0.0001, low), (-s * 2 * thick, low + 0.001))):
        wide2 = 1.6 * wide if b[1] == top else wide
        for order in (1, -1):
            steel.face([(a[0], -wide, a[1]), (a[0], wide, a[1]), (b[0], wide2, b[1]), (b[0], -wide2, b[1])][::order])
    if s > 0:
        dull.tube([(0, -0.0058, 0), (0, 0.0058, 0)], 0.0046, 20)
        dull.tube([(0.0078 * math.cos(t) * 0.55, 0.0008 * (t - 9) * 0.4, 0.012 + 0.0078 * math.sin(t) * 0.55) for t in np.linspace(0, 18, 60)], 0.0006, 8)  # its spring


def room(shapes):
    a, b, c, d, top = ROOM
    shapes["floor"].face([(a, c, FLOOR), (b, c, FLOOR), (b, d, FLOOR), (a, d, FLOOR)])
    shapes["ceiling"].face([(a, c, top), (a, d, top), (b, d, top), (b, c, top)])
    line = 0.55  # dark paint below, and light paint above
    for name, low, high in (("lower wall", FLOOR, line), ("wall", line, top)):
        shapes[name].face([(b, d, low), (b, c, low), (b, c, high), (b, d, high)])
        shapes[name].face([(a, c, low), (a, d, low), (a, d, high), (a, c, high)])
        shapes[name].face([(a, d, low), (b, d, low), (b, d, high), (a, d, high)])
        shapes[name].face([(b, c, low), (a, c, low), (a, c, high), (b, c, high)])
    for x0, y0, x1, y1 in ((b, c, b, d), (a, d, b, d), (a, c, b, c), (a, c, a, d)):  # a skirting board
        shapes["black"].block(((x0 + x1) / 2, (y0 + y1) / 2, FLOOR + 0.05), (max(abs(x1 - x0) / 2, 0.008), max(abs(y1 - y0) / 2, 0.008), 0.05), soft=0.002)


def dress(plan, kind=None):
    """The seen model of a layout, as an MjSpec. Its joints are those of env/scene.py, in the same order."""
    kind = kind or arms.this_robot()
    spec = scene.build(plan, not LIGHT, kind)
    spec.modelname = "workshop"
    spec.stat.extent, spec.stat.center = 3.0, [0.3, 0, 0.2]
    spec.visual.map.zfar, spec.visual.map.znear = 10, 0.003
    for old in [*spec.equalities, *spec.flexes]:  # the wires are drawn from the places of their corners
        spec.delete(old)
    for geom in list(spec.geoms):  # also the contact shapes of the robot
        if geom.classname and "visual" in geom.classname.name or geom.name == "robot/wrist camera" or LIGHT and geom.parent.name.startswith("robot/") and geom.type == mujoco.mjtGeom.mjGEOM_MESH:
            geom.contype = geom.conaffinity = 0
        else:
            spec.delete(geom)
    for geom in spec.geoms:
        geom.group = 2  # the contact shapes of the robot are in a group that nobody draws
    moving = ["button", *(f"key {i}" for i in range(1, KEYS + 1))]
    for name in ("turntable", "bomb", "cutters near", "cutters far", *moving):  # the weight is never used, but a body that moves needs one
        body = spec.body(name)
        body.mass, body.inertia, body.explicitinertial = 1.0, [1.0, 1.0, 1.0], True
    wide = materials(spec)
    light(spec)

    def hang(body, make):
        shapes = {name: Shape(wide.get(name, 1.0)) for name in [*SURFACE, *PLAIN, *SHINE]}
        make(shapes)
        for material, shape in shapes.items():
            if shape.faces:
                name = f"{body.name or 'room'} {material} seen"
                shape.add_to(spec, name)
                body.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_MESH, meshname=name, material=material, contype=0, conaffinity=0, mass=0)

    world = spec.worldbody
    hang(world, lambda s: table_shapes(s, kind.wheels))
    hang(spec.body("turntable"), turntable_shapes)
    hang(spec.body("bomb"), lambda s: seen.still(spec, spec.body("bomb"), s, plan))
    hang(spec.body("stand"), stand_shapes)
    hang(spec.body("cutters near"), lambda s: cutter_shapes(s, 1))
    hang(spec.body("cutters far"), lambda s: cutter_shapes(s, -1))
    for name in moving:
        hang(spec.body(name), lambda s, name=name: seen.moving(spec, spec.body(name), name, s, plan))
    seen.add_lights(spec, plan)
    seen.add_wires(spec, plan)

    seen.written(spec, "pages", 0.290, 0.210, pages, rough=0.9, dots=min(1400, 2 * MOST))
    x, y, turn, _, _ = lay.THINGS["manual"]
    book = world.add_body(name="manual", pos=[x, y, 0], quat=scene.spin("z", math.radians(turn)))
    hang(book, manual_shapes)
    seen.card_mesh(spec, "pages", [(-0.145, -0.105, 0.0097), (0.145, -0.105, 0.0097), (0.145, 0.105, 0.0097), (-0.145, 0.105, 0.0097)])
    seen.show(book, "pages")

    for name, (x, y, z, turn) in {**{name: (x, y, 0.0, turn) for name, (x, y, turn, _, _) in lay.THINGS.items() if name != "manual"}, **({} if LIGHT else AROUND)}.items():
        prop = Prop(name)
        low = -prop.low[2] if name not in ("wall_clock", "mounted_fluorescent_lights", "desk_lamp_arm_01") else 0.0
        half = math.radians(turn) / 2
        quat = [math.cos(half), 0, 0, math.sin(half)]
        if name == "pliers":  # the file has them upright
            quat, low = [v / math.sqrt(2) for v in (math.cos(half), math.cos(half), math.sin(half), math.sin(half))], 0.009
        body = world.add_body(name=name, pos=[x, y, z + low], quat=quat)
        for mesh, material in prop.add_to(spec, MOST if name in lay.THINGS else min(MOST, 512)):
            body.add_geom(name=mesh, type=mujoco.mjtGeom.mjGEOM_MESH, meshname=mesh, material=material, contype=0, conaffinity=0, mass=0)
    return spec

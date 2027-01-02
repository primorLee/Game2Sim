"""The bomb as the cameras see it: its casing, the modules, the labels on its sides, and everything that lights up or changes.

Nothing here has contact. The places come from env/layout.py and env/scene.py, so what is seen stands where the robot feels it. All shapes, letters, and digits are our own.
In the frame of the bomb, x points up along the front, y to the left, and z out of the front, as u, v, and n in env/layout.py.
"""

import math

import mujoco
import numpy as np

from env import layout as lay
from env import scene
from env.manual import KEYS, STAGES, STRIP
from look.shapes import Shape

WIRE_R = 0.0016  # m. The wires are drawn half a millimeter thicker than the soft wires of the physics, as if their insulation gave way first
AWAY = np.array((0.0, 0.0, -6.0))  # below the floor, where no camera looks. What is not lit waits there
PAINT = {"red": "wire red", "blue": "wire blue", "yellow": "wire yellow", "white": "wire white", "black": "wire black"}


# pictures with words

def font(size):
    from PIL import ImageFont

    return ImageFont.load_default(size=max(6, round(size)))


def written(spec, name, wide, high, draw, rough=0.5, metallic=0.0, dots=512):
    """A material with something printed on it. `draw` gets a pen and the size of the picture."""
    from PIL import Image, ImageDraw

    size = (max(8, round(wide * dots / max(wide, high))), max(8, round(high * dots / max(wide, high))))
    picture = Image.new("RGB", size, (226, 220, 200))
    draw(ImageDraw.Draw(picture), size)
    texture = spec.add_texture(name=name, type=mujoco.mjtTexture.mjTEXTURE_2D, colorspace=mujoco.mjtColorSpace.mjCOLORSPACE_SRGB, width=size[0], height=size[1], nchannel=3)
    texture.data = np.asarray(picture).tobytes()
    material = spec.add_material(name=name, metallic=metallic, roughness=rough)
    material.textures[int(mujoco.mjtTextureRole.mjTEXROLE_RGB)] = name


def card_mesh(spec, name, corners):
    """A thin card. Its corners are lower left, lower right, upper right, and upper left, as a reader sees them."""
    mesh = spec.add_mesh(name=name)
    mesh.inertia = mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL
    corners = [np.asarray(p, float) for p in corners]
    flat = np.cross(corners[1] - corners[0], corners[3] - corners[0])
    flat /= np.linalg.norm(flat)
    low = [p - 0.0004 * flat for p in corners]
    mesh.uservert, mesh.usernormal = np.ravel(corners + low), np.ravel([flat] * 4 + [-flat] * 4)
    mesh.usertexcoord = np.ravel([(0, 1), (1, 1), (1, 0), (0, 0)] * 2)
    mesh.userface = mesh.userfacenormal = mesh.userfacetexcoord = np.ravel([(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)])


def show(body, name, material=None):
    body.add_geom(type=mujoco.mjtGeom.mjGEOM_MESH, meshname=name, material=material or name, contype=0, conaffinity=0, mass=0)


def front(u, v, n, high, wide):
    """A card on the front of the bomb."""
    return [(u - high / 2, v + wide / 2, n), (u - high / 2, v - wide / 2, n), (u + high / 2, v - wide / 2, n), (u + high / 2, v + wide / 2, n)]


def sign(text, back=(24, 24, 26), ink=(228, 222, 205), tall=0.62, line=True):
    def draw(pen, size):
        pen.rectangle((0, 0, *size), fill=back)
        if line:
            pen.rectangle((3, 3, size[0] - 4, size[1] - 4), outline=ink, width=2)
        size_ = tall * size[1]
        while size_ > 6 and pen.textlength(text, font=font(size_)) > 0.90 * size[0]:
            size_ *= 0.94
        pen.text((size[0] / 2, size[1] / 2), text, font=font(size_), fill=ink, anchor="mm", stroke_width=max(1, round(size_ / 28)), stroke_fill=ink)

    return draw


# the casing

def casing(shapes):
    metal, steel, dark = shapes["casing"], shapes["steel"], shapes["dark metal"]
    corners = scene.casing()  # front: u-v-, u-v+, u+v-, u+v+, and then the same for the back
    a, b, c, d, e, f, g, h = corners
    for k, side in enumerate(((a, b, f, e), (d, c, g, h), (c, a, e, g), (b, d, h, f), (f, h, g, e), (a, c, d, b))):
        side = side if np.cross(np.subtract(side[1], side[0]), np.subtract(side[2], side[0])) @ (np.mean(side, axis=0) - np.mean(corners, axis=0)) > 0 else side[::-1]
        metal.face(side, shift=(0.13 * k, 0.29 * k))
    for p, q in ((a, e), (b, f), (c, g), (d, h), (e, f), (f, h), (h, g), (g, e)):  # rounded edges
        steel.tube([p, q], 0.0028, 12)
    hu, hv, rim = lay.HALF_U, lay.HALF_V, lay.RIM
    for s in (-1, 1):  # the frame around the front
        metal.block((0, s * (hv + rim / 2), -0.0015), (hu + 0.002, rim / 2, 0.0030), soft=0.0012, shift=(0.4, 0.1 * s))
        metal.block((s * hu, 0, -0.0015), (0.0035, hv + rim, 0.0036), soft=0.0014, shift=(0.1 * s, 0.6))
        for t in (-1, 1):
            dark.block((s * (hu - 0.004), t * (hv + 0.002), 0.0008), (0.0095, 0.0125, 0.0022), soft=0.0010)
            screw(shapes, s * (hu - 0.006), t * (hv + 0.006), 0.0030, 0.0030, s + t)
    for v in (-lay.CELL / 2, lay.CELL / 2):  # the bars between the modules
        metal.block((0, v, 0.0008), (hu - 0.004, 0.0028, 0.0018), soft=0.0008)
    metal.block((0, 0, 0.0008), (0.0028, hv, 0.0018), soft=0.0008)
    for s in (-1, 1):  # a handle on the lower side, and feet on the back, as on any case
        dark.block((-hu - 0.004, s * 0.060, -0.032), (0.004, 0.010, 0.012), soft=0.0015)
        for t in (-1, 1):
            dark.block((s * 0.080, t * 0.130, -lay.THICK - 0.003), (0.012, 0.012, 0.003), soft=0.0015)
    dark.tube([(-hu - 0.006, 0.060, -0.032), (-hu - 0.020, 0.054, -0.032), (-hu - 0.024, 0.040, -0.032), (-hu - 0.024, -0.040, -0.032), (-hu - 0.020, -0.054, -0.032), (-hu - 0.006, -0.060, -0.032)], 0.0048, 14)
    steel.tube([(0.0, 0.02, -lay.THICK), (0.0, 0.02, -lay.THICK - 0.03)], 0.012, 18)  # the arm that carries the bomb on the turntable


def screw(shapes, x, y, z, r=0.0030, turn=0.3):
    shapes["steel"].turned((x, y, z), [(r, 0), (r, 0.0005), (0.75 * r, 0.0013), (0, 0.0015)], sides=16)
    shapes["black"].block((x, y, z + 0.0014), (0.72 * r, 0.0004, 0.0003), soft=0.0001, turn=turn)


def module(shapes, cell, empty=False):
    """The plate of one module, with a screw in each corner."""
    u, v = lay.CELLS[cell]
    plate = shapes["dark metal" if empty else "module"]
    plate.block((u, v, 0.0006), (0.0505, 0.0505, 0.0012), soft=0.0008, shift=(0.17 * cell, 0.07 * cell))
    for s in (-1, 1):
        for t in (-1, 1):
            screw(shapes, u + s * 0.0462, v + t * 0.0462, 0.0018, 0.0024, 1.3 * s + t + cell)
    if empty:  # an empty bay, closed with a ribbed lid
        for k in range(7):
            plate.block((u + (k - 3) * 0.011, v, 0.0030), (0.0028, 0.036, 0.0016), soft=0.0010, shift=(0.1 * k, 0.3))
    return u, v


def socket(shapes, u, v, r=0.0052):
    """The lamp of a module while it is dark."""
    shapes["black"].turned((u, v, 0.0016), [(r + 0.0018, 0), (r + 0.0018, 0.0018), (r, 0.0022)], sides=24)
    shapes["dark lens"].turned((u, v, 0.0020), [(r, 0), (0.86 * r, 0.0022), (0.5 * r, 0.0036), (0, 0.0040)], sides=24)


LAMP_AT = (0.0375, -0.0375)  # the lamp of a module in its cell, and the same for each of them

# digits of seven strokes: name -> middle and half size, in parts of the height
STROKES = {"a": ((0.46, 0), (0.045, 0.19)), "g": ((0, 0), (0.045, 0.19)), "d": ((-0.46, 0), (0.045, 0.19)), "f": ((0.23, 0.24), (0.175, 0.045)), "b": ((0.23, -0.24), (0.175, 0.045)), "e": ((-0.23, 0.24), (0.175, 0.045)), "c": ((-0.23, -0.24), (0.175, 0.045))}
LIT = ("abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcdfg")
CLOCK_HIGH, CLOCK_TOP, CLOCK_V = 0.034, 0.0078, (0.0340, -0.0060, -0.0330)  # the height of a digit, its face over the panel, and where the minutes, tens, and seconds are across
DISPLAY = (0.017, 0.0055)  # the display of Memory in its cell
STAGE_V, STAGE_U = -0.0505, lambda k: -0.040 + 0.0125 * k  # the five lights at its right side, from the bottom


def stroke(shape, name, high, middle=(0, 0, 0)):
    (x, y), (a, b) = STROKES[name]
    shape.block((middle[0] + high * x, middle[1] + high * y, middle[2]), (high * a, high * b, 0.0005), soft=0.0004)


def still(spec, body, shapes, plan):
    """Everything on the bomb that never moves."""
    casing(shapes)
    cells, black, steel, brass = plan["cells"], shapes["black"], shapes["steel"], shapes["brass"]
    for cell in range(6):
        if cell not in (lay.CLOCK_CELL, *cells.values()):
            module(shapes, cell, empty=True)
    # the countdown
    u, v = module(shapes, lay.CLOCK_CELL)
    black.block((u, v, 0.0040), (0.0300, 0.0480, 0.0033), soft=0.0018)
    shapes["glass black"].block((u - 0.003, v, 0.0068), (0.0215, 0.0440, 0.0006), soft=0.0003)
    for across in CLOCK_V:
        for name in STROKES:
            stroke(shapes["dark red"], name, CLOCK_HIGH, (u - 0.003, v + across, CLOCK_TOP - 0.0006))
    for s in (-1, 1):  # two boxes for the strikes
        black.block((u + 0.0375, v + s * 0.014, 0.0030), (0.0070, 0.0100, 0.0022), soft=0.0010)
        shapes["glass black"].block((u + 0.0375, v + s * 0.014, 0.0052), (0.0055, 0.0085, 0.0005), soft=0.0002)
    # Wires: two rows of six screws, and the steel clamps that hold the wires
    u, v = module(shapes, cells["wires"])
    socket(shapes, u + LAMP_AT[0] + 0.006, v + LAMP_AT[1] - 0.006, 0.0042)
    for s in (-1, 1):
        across = v + s * (lay.WIRE_SPAN / 2 + 0.004)
        black.block((u, across + s * 0.002, 0.0045), (0.0425, 0.0068, 0.0030), soft=0.0014)
        for slot in range(6):
            at = u + lay.wire_u(slot)
            used = slot in plan["slots"]
            if used:
                steel.block((at, v + s * (lay.WIRE_SPAN / 2 + 0.002), lay.RISE / 2 + 0.001), (0.0040, 0.0030, lay.RISE / 2 + 0.002), soft=0.0008)
            brass.turned((at, across + s * 0.0045, 0.0074), [(0.0026, 0), (0.0026, 0.0012), (0.0019, 0.0019), (0, 0.0020)], sides=14)
    # the Button: a ring around it, and the strip
    u, v = module(shapes, cells["button"])
    socket(shapes, u + LAMP_AT[0] + 0.006, v + LAMP_AT[1] - 0.006, 0.0042)
    a, b = u + lay.BUTTON_AT[0], v + lay.BUTTON_AT[1]
    r = lay.BUTTON_R
    steel.turned((a, b, 0.0012), [(r + 0.0062, 0), (r + 0.0062, 0.0030), (r + 0.0045, 0.0045), (r + 0.0015, 0.0045), (r + 0.0015, 0.0)], sides=56)
    a, b = u + lay.STRIP_AT[0], v + lay.STRIP_AT[1]
    black.block((a, b, 0.0030), (0.0270, 0.0082, 0.0024), soft=0.0012)
    shapes["dark lens"].block((a, b, 0.0056), (0.0240, 0.0055, 0.0006), soft=0.0003)
    # Memory
    u, v = module(shapes, cells["memory"])
    socket(shapes, u + LAMP_AT[0] + 0.006, v + LAMP_AT[1] - 0.006, 0.0042)
    black.block((u + DISPLAY[0], v + DISPLAY[1], 0.0040), (0.0235, 0.0300, 0.0032), soft=0.0016)
    shapes["glass black"].block((u + DISPLAY[0], v + DISPLAY[1], 0.0070), (0.0205, 0.0265, 0.0006), soft=0.0003)
    for name in STROKES:
        stroke(shapes["dark green"], name, 0.030, (u + DISPLAY[0], v + DISPLAY[1], 0.0074))
    wide, high = lay.CAP[1] + 0.0016, lay.CAP[0] + 0.0016
    for i in range(1, KEYS + 1):
        at, across = u + lay.KEY_U, v + lay.key_v(i)
        for s in (-1, 1):
            black.block((at + s * (high + 0.0004), across, 0.0030), (0.0012, wide + 0.0010, 0.0022), soft=0.0005)
            black.block((at, across + s * (wide + 0.0003), 0.0030), (high, 0.0010, 0.0022), soft=0.0005)
    for k in range(STAGES):
        shapes["black"].block((u + STAGE_U(k), v + STAGE_V, 0.0024), (0.0050, 0.0036, 0.0016), soft=0.0006)
        shapes["dark lens"].block((u + STAGE_U(k), v + STAGE_V, 0.0041), (0.0036, 0.0024, 0.0005), soft=0.0002)
    sides(spec, body, shapes, plan)


def sides(spec, body, shapes, plan):
    """The serial number, the batteries, and the indicators. None of it stands out farther than the front frame."""
    for side, slot, kind, what in plan["sides"]:
        at, out = (np.array(p, float) for p in lay.side_place(side, slot))
        right = np.array((1.0, 0, 0)) if side == "right" else np.array((0, 1.0, 0))  # as a reader sees it, with the front of the bomb above
        up = np.cross(out, right)
        frame = np.stack([right, up, out], 1)

        def box(name, middle, half, soft=0.0008):
            """A box given along right, up, and out. It is turned with the side of the casing."""
            shape = shapes[name]
            begin = len(shape.corners)
            shape.block(middle, half, soft=soft)
            put(shape, begin)

        def put(shape, begin):
            for i in range(begin, len(shape.corners)):
                shape.corners[i], shape.normals[i] = at + frame @ shape.corners[i], frame @ shape.normals[i]

        def label(name, x, y, z, wide, high, draw, **more):
            written(spec, name, wide, high, draw, dots=384, **more)
            card_mesh(spec, name, [at + frame @ np.array(p) for p in ((x - wide / 2, y - high / 2, z), (x + wide / 2, y - high / 2, z), (x + wide / 2, y + high / 2, z), (x - wide / 2, y + high / 2, z))])
            show(body, name)

        tag = f"{side} {slot}"
        if kind == "serial":
            box("steel", (0, 0, 0.0010), (0.041, 0.0195, 0.0010))
            label(f"{tag} serial", 0, -0.0045, 0.0024, 0.076, 0.026, sign(what, (232, 226, 206), (18, 18, 20), 0.86, False))
            label(f"{tag} words", 0, 0.0135, 0.0024, 0.076, 0.0085, sign("SERIAL No.", (28, 46, 74), (232, 226, 206), 0.74, False))
        elif kind == "batteries":
            box("black", (0, 0, 0.0012), (0.036, 0.0200, 0.0012))
            for s in (-1, 1):
                box("black", (s * 0.0345, 0, 0.0045), (0.0018, 0.0200, 0.0045))
                box("black", (0, s * 0.0188, 0.0035), (0.034, 0.0012, 0.0035))
            for k in range(what):
                r, y = (0.0066, 0.0) if what == 1 else (0.0052, 0.0088 * (1 - 2 * k))
                begin = {name: len(shapes[name].corners) for name in ("battery", "brass", "steel")}
                flip = -1 if k else 1
                shapes["battery"].tube([(-flip * 0.030, y, r + 0.0018), (flip * 0.012, y, r + 0.0018)], r, 22)
                shapes["brass"].tube([(flip * 0.012, y, r + 0.0018), (flip * 0.0285, y, r + 0.0018)], r, 22)
                shapes["steel"].tube([(flip * 0.0285, y, r + 0.0018), (flip * 0.0315, y, r + 0.0018)], 0.35 * r, 14)
                for name, first in begin.items():
                    put(shapes[name], first)
        else:
            name, lit = what
            box("black", (0, 0, 0.0016), (0.036, 0.0125, 0.0016))
            label(f"{tag} name", 0.010, 0, 0.0035, 0.046, 0.018, sign(name, (232, 226, 206), (18, 18, 20), 0.84))
            lens = shapes["lit white" if lit else "dark lens"]
            begin = len(lens.corners)
            lens.turned((-0.0240, 0, 0.0030), [(0.0072, 0), (0.0062, 0.0030), (0.0036, 0.0048), (0, 0.0054)], sides=26)
            put(lens, begin)


def moving(spec, body, name, shapes, plan):
    """The button and the keys. Their own frames begin at their top."""
    if name == "button":
        color, r = plan["bomb"]["button"]["color"], lay.BUTTON_R
        shapes[f"button {color}"].turned((0, 0, 0), [(r, -0.014), (r, -0.0030), (r - 0.0009, -0.0009), (r - 0.0030, 0.0), (0, 0.0)], sides=64)
        word = plan["bomb"]["button"]["word"]
        back = tuple(round(255 * (1.055 * c ** (1 / 2.4) - 0.055)) for c in scene.COLORS[color][:3])  # the picture holds brightness as the eye sees it, and the color of the button as the light does
        written(spec, "word", 0.044, 0.014, sign(word, back, (20, 20, 22) if color in ("yellow", "white") else (240, 238, 230), 0.72, False), dots=384, rough=0.34)
        card_mesh(spec, "word", front(0, 0, 0.0004, 0.014, 0.044))
        show(body, "word")
    else:
        a, b, _ = lay.CAP
        shapes["ivory"].block((0, 0, -0.0055), (a, b, 0.0055), soft=0.0014)


# what lights up or changes

def strokes_of(digit):
    return LIT[digit]


def lights(plan):
    """Everything that is only there at times: name, the body it is fixed to, its place there, how it is drawn, and a test on the numbers that env/recording.py keeps in `shown`."""
    out, cells = [], plan["cells"]
    add = lambda name, parent, at, draw, test: out.append((name, parent, np.array(at, float), draw, test))
    u, v = lay.CELLS[lay.CLOCK_CELL]
    for place, across in enumerate(CLOCK_V):
        for name in STROKES:
            add(f"clock {place}{name}", "bomb", (u - 0.003, v + across, CLOCK_TOP), ("stroke", name, CLOCK_HIGH, "lit red"), lambda shown, place=place, name=name: name in LIT[shown[place]])
    add("clock dots", "bomb", (u - 0.003, v + 0.0150, CLOCK_TOP), ("dots", "lit red"), lambda shown: True)
    for k in range(2):
        add(f"strike {k}", "bomb", (u + 0.0375, v + 0.014 * (1 - 2 * k), 0.0058), ("cross", "lit red"), lambda shown, k=k: shown[3] > k)
    for k, name in enumerate(("wires", "button", "memory")):
        a, b = lay.CELLS[cells[name]]
        add(f"solved {name}", "bomb", (a + LAMP_AT[0] + 0.006, b + LAMP_AT[1] - 0.006, 0.0022), ("lamp", 0.0043, "lit green"), lambda shown, k=k: shown[4 + k] == 1)
    a, b = lay.CELLS[cells["button"]]
    for k, color in enumerate(STRIP, 1):
        add(f"strip {color}", "bomb", (a + lay.STRIP_AT[0], b + lay.STRIP_AT[1], 0.0060), ("block", (0.0238, 0.0053, 0.0006), f"lit {color}"), lambda shown, k=k: shown[7] == k)
    a, b = lay.CELLS[cells["memory"]]
    for name in STROKES:
        add(f"display {name}", "bomb", (a + DISPLAY[0], b + DISPLAY[1], 0.0078), ("stroke", name, 0.030, "lit amber"), lambda shown, name=name: shown[8] > 0 and name in LIT[shown[8]])
    for i in range(1, KEYS + 1):
        for digit in range(1, 5):
            add(f"label {i} {digit}", f"key {i}", (0, 0, 0.0004), ("digit", digit), lambda shown, i=i, digit=digit: shown[8 + i] == digit)
    for k in range(STAGES):
        add(f"stage {k}", "bomb", (a + STAGE_U(k), b + STAGE_V, 0.0045), ("block", (0.0035, 0.0023, 0.0006), "lit green"), lambda shown, k=k: shown[8 + KEYS + 1] > k)
    return out


def add_lights(spec, plan):
    """One small body for each of them. View moves it into its place when it is lit, and out of sight when it is not."""
    for digit in range(1, 5):
        written(spec, f"digit {digit}", 0.016, 0.022, sign(str(digit), (219, 213, 195), (18, 18, 20), 1.0, False), dots=128, rough=0.45)
        card_mesh(spec, f"digit {digit}", front(0, 0, 0, 0.022, 0.016))
    for name, _, _, (kind, *how), _ in lights(plan):
        body = spec.worldbody.add_body(name=f"light {name}", pos=AWAY, mocap=True)
        if kind == "digit":
            show(body, f"digit {how[0]}")
            continue
        shape, material = Shape(1.0), how[-1]
        if kind == "stroke":
            stroke(shape, how[0], how[1])
        elif kind == "dots":
            for x in (-0.007, 0.007):
                shape.block((x, 0, 0), (0.0017, 0.0017, 0.0005), soft=0.0004)
        elif kind == "cross":
            for turn in (math.pi / 4, -math.pi / 4):
                shape.block((0, 0, 0), (0.0056, 0.0011, 0.0005), soft=0.0003, turn=turn)
        elif kind == "lamp":
            r = how[0]
            shape.turned((0, 0, 0), [(r, 0), (0.86 * r, 0.0024), (0.5 * r, 0.0039), (0, 0.0043)], sides=24)
        else:
            shape.block((0, 0, 0), how[0], soft=0.0003)
        shape.add_to(spec, f"light {name}")
        show(body, f"light {name}", material)


# the wires

def wire_parts(plan):
    """The pieces of which a wire is drawn: (name of its body, wire, side, piece). Piece number WIRE["parts"] is the copper at its end."""
    return [(f"{k} {side} {i}", k, side, i) for k in range(1, len(plan["slots"]) + 1) for side in ("left", "right") for i in range(scene.WIRE["parts"] + 1)]


def wire_points(plan):
    """Where the corners of every half of a wire are before anybody touches it, in the frame of the bomb."""
    (cu, cv), parts, out = lay.CELLS[plan["cells"]["wires"]], scene.WIRE["parts"], {}
    for k, slot in enumerate(plan["slots"], 1):
        for side, s in (("left", 1), ("right", -1)):
            out[k, side] = np.array([scene.wire_point(cu, cv, slot, s, i) for i in range(parts + 1)])
    return out


def add_wires(spec, plan):
    points, capsule = wire_points(plan), mujoco.mjtGeom.mjGEOM_CAPSULE
    for name, k, side, i in wire_parts(plan):
        body = spec.worldbody.add_body(name=f"piece {name}", pos=AWAY, mocap=True)
        if i < scene.WIRE["parts"]:
            long = float(np.linalg.norm(points[k, side][i + 1] - points[k, side][i]))
            body.add_geom(type=capsule, size=[WIRE_R, long / 2, 0], material=PAINT[plan["bomb"]["wires"][k - 1]], contype=0, conaffinity=0, mass=0)
        else:
            body.add_geom(type=capsule, size=[0.0008, 0.0014, 0], material="copper", contype=0, conaffinity=0, mass=0)


def place_all(model, data, plan, shown):
    """Moves the lights and the pieces of the wires to where they belong in this row. The bodies of the level have to be in place already."""
    for name, parent, at, _, test in lights(plan):
        slot, body = model.body(f"light {name}").mocapid[0], data.body(parent)
        data.mocap_pos[slot] = body.xpos + body.xmat.reshape(3, 3) @ at if test(shown) else AWAY
        data.mocap_quat[slot] = body.xquat
    bomb, parts = data.body("bomb"), scene.WIRE["parts"]
    points = {key: [bomb.xpos + bomb.xmat.reshape(3, 3) @ rest[i] if i < 2 else data.body(f"wire {key[0]} {key[1]}_{i}").xpos for i in range(parts + 1)] for key, rest in wire_points(plan).items()}
    for name, k, side, i in wire_parts(plan):
        slot, line = model.body(f"piece {name}").mocapid[0], points[k, side]
        a, b = (line[i], line[i + 1]) if i < parts else (line[-2], line[-1])
        way = (b - a) / max(1e-9, float(np.linalg.norm(b - a)))
        data.mocap_pos[slot] = (a + b) / 2 if i < parts else b + 0.0012 * way
        mujoco.mju_quatZ2Vec(data.mocap_quat[slot], way)

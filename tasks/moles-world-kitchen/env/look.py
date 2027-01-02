"""What is only seen: a real-looking restaurant kitchen, drawn over the plain shapes of env/world.py.

The room is a second model beside the one that is simulated, so nothing in it can touch, weigh, or block anything.
The pots, the buttons, the lamps of the stoves and the shell of the robot move, so they are drawn inside the
simulated model, without mass or contact. A trial gives the same numbers with and without all of it.

The stations stand as in the kitchen of the game: red single stoves in a row, each with a round clock, mint double sinks
and blue fridges along the wall, and a partition of wooden posts and glass with a serving window and an arched doorway.
Behind it guests can sit at round tables. All of it is our own design after real things. Surfaces, furniture and some of
the food are scans, see ASSETS.md.
"""

import functools
import math

import mujoco
import numpy as np
from mujoco import mjrf

from env.shapes import FILES, arch, bend, block, cloth, drape, join, ring, lathe, lump, pack, put, scans, spin, tube
from env.layout import ARCHES, ASIDE, BAR, BUTTON, COOL_HIGH, DIAL, LINE, PASS, RAIL, ROOM, ROW, SHELF, SINK, SINKS, STOVE, TALL, TALL_SIZE, TOP, WALL
from env.layout import FRONT as COOL_FRONT, doorway, fridge as fridge_ends, posts, props

SEEN = 'contype="0" conaffinity="0" group="2" mass="0"'
LIGHT, AIR = 40, 7000  # how bright the lamps and the daylight are
HIGH = 2.7  # m, the ceiling
FRONT = -5.2  # y of the wall behind the guests
SURFACES = ("long_white_tiles", "wood_table_001")
MADE = ("stone_floor", "plaster", "steel", "iron", "red_enamel", "dark_enamel", "stove_top", "fridge", "mint", "lilac", "drinks", "walnut", "honey", "cloth_plum", "cloth_rose", "towel", "dial_face", "poster_day", "poster_dusk", "poster_menu")  # our own, by pilot/make_surfaces.py
MODELS = ("round_wooden_table_01", "dining_chair_02", "hanging_industrial_lamp", "wooden_cutting_board", "yellow_onion", "sweet_potato", "food_apple_01",
          "wooden_bowl_01", "wicker_basket_01", "wooden_spoon", "jug_01", "wall_clock")
# name: color, roughness, metallic, and what else the material needs
PLAIN = {
         "rubber": (".03 .03 .03 1", .8, 0, ""), "black": (".025 .025 .028 1", .45, 0, ""), "ceiling": (".80 .78 .73 1", .9, 0, ""),
         "glass": (".10 .13 .12 .10", .05, 0, ""), "dark_glass": (".02 .02 .025 1", .08, 0, 'specular=".7"'), "glaze": (".36 .045 .035 1", .30, 0, ""), "dome": (".9 .95 .95 .10", .03, 0, ""), "cork": (".17 .095 .05 1", .9, 0, ""), "label": (".80 .74 .60 1", .7, 0, ""), "label_red": (".42 .09 .07 1", .7, 0, ""), "cola": (".06 .022 .012 1", .12, 0, ""), "orange": (".72 .28 .035 1", .15, 0, ""), "lemon": (".74 .66 .30 1", .15, 0, ""), "bottle": (".75 .88 .84 .22", .05, 0, ""), "dial_blue": (".20 .29 .42 1", .5, 0, ""), "dial_green": (".30 .42 .29 1", .5, 0, ""), "copper": (".72 .40 .24 1", .30, 1, ""),
         "chrome": (".74 .75 .76 1", .30, 1, ""), "stone": (".72 .66 .54 1", .28, 0, ""),
         "linen": (".62 .58 .50 1", .95, 0, ""), "stripe": (".30 .05 .04 1", .95, 0, ""), "jar": (".72 .78 .76 .28", .06, 0, ""), "flour": (".80 .74 .62 1", .9, 0, ""), "beans": (".20 .07 .035 1", .6, 0, ""), "spice": (".55 .22 .04 1", .9, 0, ""), "herb": (".13 .19 .06 1", .9, 0, ""), "jar_milk": (".78 .75 .68 1", .2, 0, ""), "china": (".74 .72 .67 1", .16, 0, ""),
         "bulb": ("1 .84 .58 1", .5, 0, 'emission="14"'), "bulb_soft": ("1 .88 .66 1", .5, 0, 'emission="2.2"'), "strip": ("1 .93 .80 1", .5, 0, 'emission="5"'), "brass": (".70 .56 .28 1", .35, 1, "")}
ROBOT = {"bot_black": (".035 .035 .037 1", .6, 0, ""), "bot_gray": (".56 .565 .57 1", .42, .55, ""), "bot_dark_gray": (".16 .165 .17 1", .5, .3, ""), "bot_arm": (".50 .505 .51 1", .55, .05, ""),
         "bot_metal": (".58 .58 .58 1", .35, .8, ""), "bot_silicone": (".06 .06 .06 1", .8, 0, ""), "bot_grip_gray": (".38 .385 .39 1", .4, .7, ""), "bot_grip_black": (".03 .03 .032 1", .42, 0, ""),
         "redpaint": (".30 .030 .024 1", .30, 0, ""), "grip": (".03 .03 .032 1", .5, 0, ""), "button_steel": (".60 .60 .60 1", .38, .9, ""), "wire": (".62 .63 .64 1", .3, 1, "")}
ENAMEL = (".80 .76 .66 1", ".36 .50 .46 1", ".72 .30 .18 1", ".22 .30 .44 1", ".78 .62 .30 1", ".50 .20 .22 1")  # one color for each pot
# what is in the pots: a color and how dull it is
FOOD = {"dough": (".86 .78 .62 1", .55), "yolk": (".92 .46 .035 1", .22), "white": (".90 .88 .80 1", .35), "gravy": (".16 .055 .018 1", .18), "cream": (".60 .47 .30 1", .28), "cap": (".36 .21 .11 1", .34), "capdark": (".22 .115 .055 1", .30), "gill": (".20 .125 .075 1", .7), "crisp": (".50 .27 .08 1", .4), "stem": (".76 .68 .54 1", .6), "leaf": (".10 .22 .04 1", .6), "rice": (".84 .80 .68 1", .6)}
# the camera: soft shadows, dark places where things touch, and the colors of film
CAMERA = {"shadows.type": 3, "ao.enabled": 1, "ao.type": 2, "ao.radius": .35, "ao.power": 1.5, "ao.strength": 1.5, "ao.quality": 3, "ao.low_pass_filter": 2, "ao.upsampling": 2, "ao.bent_normals": 1,
          "cg.tone_mapping": 4, "cg.exposure": .74, "cg.contrast": 1.0, "cg.saturation": .96, "cg.temperature": -.04, "bloom.enabled": 1, "bloom.strength": .08, "aa.fxaa": 1}


def plain(table):
    return "".join(f'<material name="{k}" rgba="{c}" roughness="{r}" metallic="{m}" {more}/>' for k, (c, r, m, more) in table.items())


def scanned(names):
    out = []
    for s in names:
        out.append("".join(f'<texture name="{s}_{k}" type="2d" builtin="flat" width="1024" height="1024" colorspace="{"sRGB" if k == "rgb" else "linear"}"/>' for k in ("rgb", "normal", "orm")))
        out.append(f'<material name="{s}"><layer role="rgb" texture="{s}_rgb"/><layer role="normal" texture="{s}_normal"/><layer role="orm" texture="{s}_orm"/></material>')
    return "".join(out)


@functools.cache
def picture(name):
    from PIL import Image
    return np.asarray(Image.open(FILES / f"{name}.jpg").convert("RGB"))


def fill(m):
    """Writes the pictures into a compiled model. MuJoCo itself does not read JPG files."""
    for t in range(m.ntex):
        name = m.texture(t).name
        if not (FILES / f"{name}.jpg").exists() or m.tex_width[t] != 1024:
            continue
        high, wide, deep = m.tex_height[t], m.tex_width[t], m.tex_nchannel[t]
        m.tex_data[m.tex_adr[t]:m.tex_adr[t] + high * wide * deep] = picture(name).ravel()


# --- what moves, drawn inside the simulated model ---------------------------
def geom(kind, size, pos, material, extra=""):
    nums = lambda v: " ".join(f"{float(n):.4f}" for n in v)
    return f'<geom type="{kind}" size="{nums(size)}" pos="{nums(pos)}" material="{material}" {SEEN} {extra}/>'


def rod(a, b, radius, material, kind="capsule"):
    return f'<geom type="{kind}" size="{radius}" fromto="{" ".join(f"{float(n):.4f}" for n in (*a, *b))}" material="{material}" {SEEN}/>'


@functools.cache
def pot_shapes():
    """An enamel pot with a wire handle and a grip on top of it. The grip and the wire are where the plain shapes are, to the millimeter."""
    wall = lathe([(0, 0), (.050, 0), (.059, .003), (.064, .010), (.065, .020), (.065, .072), (.0668, .0765), (.0668, .0795), (.0648, .080), (.0628, .0775), (.0622, .070), (.0622, .058)], 48, 8)
    rim = lathe([(.0650, .0735), (.0672, .0765), (.0672, .0800), (.0644, .0806), (.0625, .0775)], 48, 8)
    side = [(0, .0575, .066), (0, .053, .112), (0, .045, .141), (0, .034, BAR)]
    wire = tube(bend(side + [(0, -y, z) for _, y, z in side[::-1]], 6), .0038, 12)
    lugs = join([put(block((.006, .0025, .008), .0015), (0, s * .0592, .068)) for s in (-1, 1)])
    grip = join([put(block((.0108, .0455, .0108), .0070, 3), (0, 0, BAR)), put(block((.014, .032, .014), .0085, 3, (.3, .1)), (0, 0, BAR))])
    caps = [put(lathe([(.0045, -.003), (.0085, -.003), (.0085, .003), (.0045, .003)], 20), (0, s * .0462, BAR - .004), spin(x=.35 * s)) for s in (-1, 1)]
    rivets = [put(lathe([(.0085, -.001), (.0080, .0022), (.0045, .0036), (0, .0038)], 20), (0, s * .0650, .066), spin(x=-s * math.pi / 2)) for s in (-1, 1)]
    wire = join([wire, *caps, *rivets])
    return {"pot_wall": wall, "pot_rim": rim, "pot_wire": join([wire, lugs]), "pot_grip": grip}


@functools.cache
def dishes():
    """What is in a pot of each dish, by material: pleated buns, fried eggs on rice, pieces of roast, and mushrooms in cream."""
    rng = np.random.default_rng(5)
    full = lambda z: lathe([(.0622, z), (.050, z + .0012), (.025, z + .002), (0, z + .002)], 40, 8)
    out = {"bun": {"dough": [full(.046)]}, "egg": {"rice": [full(.055)], "white": [], "crisp": [], "yolk": [], "leaf": []}, "roast": {"gravy": [full(.053)], "crust": [], "leaf": []}, "mushroom": {"cream": [full(.060)], "cap": [], "capdark": [], "gill": [], "stem": [], "leaf": []}}
    pleat = lambda a, h: 1 + .10 * np.clip(h, 0, 1) ** 2 * np.cos(14 * a + 5 * h) - .16 * np.clip(h - .86, 0, 1) * 7
    for k in range(4):
        a = k * math.pi / 2 + .5
        out["bun"]["dough"].append(put(lump(np.array((.0265, .0262, .0235)) * rng.uniform(.90, 1.06, 3), k, .07, 22, 84, pleat), (.031 * math.cos(a), .031 * math.sin(a), .066 + rng.uniform(-.002, .002)), spin(rng.normal(0, .16), rng.normal(0, .16), rng.uniform(0, 6))))
    for k in range(70):  # single grains of rice at the edge
        a, r = rng.uniform(0, 2 * math.pi), .060 * math.sqrt(rng.uniform(.2, .98))
        out["egg"]["rice"].append(put(lump((.0036, .0014, .0014), k, 0, 6, 8), (r * math.cos(a), r * math.sin(a), .0585 + rng.uniform(0, .0015)), spin(0, rng.normal(0, .3), rng.uniform(0, 6))))
    for k, (x, y) in enumerate(((-.022, .012), (.023, -.013))):
        ragged = lambda a, h, k=k: 1 + .10 * np.sin(3 * a + k) + .07 * np.sin(5 * a + 2 * k) + .03 * np.sin(9 * a)
        out["egg"]["white"].append(put(lump((.031, .029, .0042), 20 + k, .03, 14, 48, ragged), (x, y, .0625 + .002 * k)))
        out["egg"]["crisp"].append(put(lump((.0325, .0304, .0022), 20 + k, .03, 14, 48, ragged), (x, y, .0618 + .002 * k)))
        out["egg"]["yolk"].append(put(lump((.0118, .0115, .0085), 30 + k, .02), (x + .002, y, .0655 + .002 * k)))
    for k in range(9):
        a, r = k * 2.4, .012 + .0135 * math.sqrt(k)
        out["roast"]["crust"].append(put(lump((rng.uniform(.014, .019), rng.uniform(.012, .015), rng.uniform(.010, .013)), 40 + k, .30), (r * math.cos(a), r * math.sin(a), .0615 + (.009 if k < 2 else 0)), spin(rng.normal(0, .4), rng.normal(0, .4), rng.uniform(0, 6))))
    out["mushroom"]["cream"].append(put(lump((.056, .056, .0024), 77, .10, 18, 60, lambda a, h: 1 + .05 * np.sin(5 * a) + .04 * np.sin(9 * a + 2)), (0, 0, .0605)))
    gills = lathe([(.0134, .0012), (.010, -.0004), (.0045, .0008), (0, .001)], 24)
    for k in range(9):
        a, r = k * 2.4 + 1, .008 + .0150 * math.sqrt(k)
        where, size = (r * math.cos(a), r * math.sin(a), .0632 + rng.uniform(-.002, .002)), rng.uniform(.72, 1.18)
        turn = spin(rng.normal(0, .5) + (2.3 if k % 3 == 2 else 0), rng.normal(0, .4), rng.uniform(0, 6))
        oval, high = rng.uniform(.86, 1.12), rng.uniform(.0085, .0130)
        dome = lump((.0142 * oval, .0142 / oval, high), 60 + k, .10, 16, 28, lambda a, h: np.where(h < 0, .97, 1))
        keep = np.minimum(dome[0][:, 2], 0) * .82
        dome = (dome[0] - np.stack([0 * keep, 0 * keep, keep], 1), *dome[1:])  # flat below
        out["mushroom"]["capdark" if k % 3 == 1 else "cap"].append(put(dome, where, turn, size))
        out["mushroom"]["gill"].append(put(gills, np.array(where) - turn @ (0, 0, .0022 * size), turn, size))
        stem = tube(bend([(0, 0, .002), (.0008, .0005, -.005), (.002 * rng.normal(), .002 * rng.normal(), -.0125)], 5), np.linspace(.0036, .0049, 11), 14)
        out["mushroom"]["stem"].append(put(stem, where, turn, size))
    for dish, high, count in (("egg", .0665, 22), ("roast", .0735, 16), ("mushroom", .0635, 20)):
        for k in range(count):  # chopped green
            a, r = rng.uniform(0, 2 * math.pi), .050 * math.sqrt(rng.uniform(0, 1))
            out[dish]["leaf"].append(put(block((.0024, .0012, .0005), .0003), (r * math.cos(a), r * math.sin(a), high + rng.uniform(-.002, .001)), spin(rng.normal(0, .5), rng.normal(0, .5), rng.uniform(0, 6))))
    return {dish: {k: join(parts) for k, parts in what.items()} for dish, what in out.items()}


def pot(i, dish):
    look = {"pot_wall": f"enamel{i}", "pot_rim": "ink", "pot_wire": "wire", "pot_grip": "walnut", **{f"{dish}_{k}": "crust" if k == "crust" else f"food_{k}" for k in dishes()[dish]}}
    return "".join(f'<geom type="mesh" mesh="{k}" material="{m}" {SEEN}/>' for k, m in look.items())


def button():
    """The head of the start button of a stove, which can be pushed down."""
    return (geom("cylinder", (.0255, .0050), (0, 0, .0040), "button_steel") + geom("ellipsoid", (.0255, .0255, .0030), (0, 0, .0090), "button_steel") + geom("cylinder", (.0085, .0006), (0, 0, .0117), "redpaint")
            + geom("cylinder", (.013, .012), (0, 0, -.012), "wire"))


def door(half, high, bar, y, low, top):
    """The sliding door of the fridge: a frame of steel, a pane of glass, and the handle."""
    out = [geom("box", (half - .03, .003, high - .03), (0, 0, 0), "pane")]
    for s in (-1, 1):
        out += [geom("box", (.018, .011, high), (s * (half - .018), 0, 0), "door_frame"), geom("box", (half, .011, .022), (0, 0, s * (high - .022)), "door_frame")]
    return "".join(out) + rod((bar, y, low), (bar, y, top), .011, "wire") + rod((bar, y, low), (bar, 0, low), .007, "wire") + rod((bar, y, top), (bar, 0, top), .007, "wire")


def lamp(s, lay):
    """What shows how far the dish on a stove is: a light, which tells cooking, done and warm, or cold, and the hand of the clock."""
    x, (y, z, r), a = lay["stoves"][s], DIAL, lay["side"] * ASIDE
    hand = (f'<geom name="hand{s}" type="mesh" mesh="dial_hand" pos="{x + .016 * math.sin(a):.4f} {y - .016 * math.cos(a):.4f} {z}" quat="{math.cos(a / 2):.5f} 0 0 {math.sin(a / 2):.5f}" material="grip" {SEEN}/>')
    return hand + (f'<geom name="lamp{s}" type="cylinder" size=".017 .005" pos="{x + .17:.3f} {STOVE[1] - .004:.3f} {TOP + .17}" euler="1.5708 0 0" material="lamp{s}" {SEEN}/>'
            + f'<geom type="cylinder" size=".022 .004" pos="{x + .17:.3f} {STOVE[1] - .001:.3f} {TOP + .17}" euler="1.5708 0 0" material="ink" {SEEN}/>')


def prop(name, scan):
    """What is seen of a loose thing."""
    return "".join(f'<geom type="mesh" mesh="{name}_{k}" material="{scan}" {SEEN}/>' for k in range(len(scans(scan))))


def assets(lay):
    out = plain(ROBOT) + plain({"ink": PLAIN["black"], "brass": PLAIN["brass"], "pane": (".75 .85 .84 .10", .04, 0, ""), "door_frame": (".10 .105 .11 1", .4, .6, "")})
    out += "".join(f'<material name="enamel{i}" rgba="{ENAMEL[i % len(ENAMEL)]}" roughness=".2" metallic="0"/>' for i in range(len(lay["dishes"])))
    out += "".join(f'<material name="food_{d}" rgba="{c}" roughness="{r}" metallic="0"/>' for d, (c, r) in FOOD.items())
    out += scanned(["crust", "walnut"]) + '<mesh name="dial_hand" file="dial_hand.msh" inertia="shell"/>'
    out += "".join(f'<mesh name="{d}_{k}" file="{d}_{k}.msh" inertia="shell"/>' for d in sorted(set(lay["dishes"])) for k in dishes()[d])
    out += "".join(f'<material name="lamp{s}" rgba=".25 .25 .25 1" roughness=".3" metallic="0" emission="0"/>' for s in range(len(lay["stoves"])))
    out += scanned(sorted({p[1] for p in props(lay)}))
    out += "".join(f'<mesh name="{p[0]}_{k}" file="{p[0]}_{k}.msh" inertia="shell"/>' for p in props(lay) for k in range(len(scans(p[1]))))
    return out + "".join(f'<mesh name="{k}" file="{k}.msh" inertia="shell"/>' for k in pot_shapes())


def files(lay):
    out = {f"{k}.msh": pack(p) for k, p in pot_shapes().items()}
    out |= {f"{d}_{k}.msh": pack(part) for d in sorted(set(lay["dishes"])) for k, part in dishes()[d].items()}
    r = DIAL[2]
    out["dial_hand.msh"] = pack(join([put(block((.0034, .0012, r * .40), .001), (0, 0, r * .32)), put(lathe([(0, 0), (.009, 0), (.009, .005), (0, .006)], 20), (0, 0, 0), spin(x=math.pi / 2))]))
    for name, scan, *_, size, shape, kg in props(lay):
        for k, part in enumerate(scans(scan)):
            out[f"{name}_{k}.msh"] = pack(put(part, (0, 0, 0), size=size))
    return out


# --- the room, which stands still ---------------------------------------------
class Kitchen:
    def __init__(self, lay):
        self.lay, self.shapes, self.lights = lay, {}, []
        rng = np.random.default_rng(lay["seed"] + 11)
        self.room()
        for x in lay["stoves"]:
            self.stove(x)
        self.wash(rng)
        self.prep(rng)
        self.fridge(rng)
        self.partition()
        self.tools(rng)
        self.guests(rng)
        self.till(rng)

    def add(self, material, *parts):
        self.shapes.setdefault(material, []).extend(parts)

    def scan(self, name, pos, turn=0.0, size=1.0, materials=None):
        for k, part in enumerate(scans(name)):
            self.add((materials or {}).get(k, name), put(part, pos, spin(z=turn), size))

    def box(self, material, lo, hi, r=.004, scale=1.0, shift=(0, 0)):
        lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float)
        scale *= 1.7 if material == "honey" else 1
        self.add(material, put(block((hi - lo) / 2, r, scale, shift), (lo + hi) / 2))

    def spot(self, pos, power, cutoff=60, color="1 .93 .82", shadow=True, soft=.12):
        self.lights.append(f'<light type="spot" pos="{pos[0]:.3f} {pos[1]:.3f} {pos[2]:.3f}" dir="0 0 -1" cutoff="{cutoff}" exponent="1" diffuse="{color}" intensity="{power * LIGHT}" range="8" bulbradius="{soft}" castshadow="{"true" if shadow else "false"}"/>')

    def room(self):
        self.box("stone_floor", (-ROOM, FRONT, -.02), (ROOM, WALL, 0), .001, .80)
        self.box("ceiling", (-ROOM, FRONT, HIGH), (ROOM, WALL, HIGH + .02), .001)
        self.box("plaster", (-ROOM, WALL, 0), (ROOM, WALL + .03, HIGH), .001, .5)
        self.box("plaster", (-ROOM, FRONT - .03, 0), (ROOM, FRONT, HIGH), .001, .5)
        for s in (-1, 1):
            self.box("plaster", (min(s * ROOM, s * (ROOM + .03)), FRONT, 0), (max(s * ROOM, s * (ROOM + .03)), WALL, HIGH), .001, .5, (.3, .1))
            self.box("walnut", (min(s * ROOM, s * (ROOM - .014)), FRONT, 0), (max(s * ROOM, s * (ROOM - .014)), WALL, .12), .004, 1.2)
        self.box("long_white_tiles", (-ROOM, WALL - .008, SINK[2]), (ROOM, WALL, 1.60), .002, 1.1)  # tiles above the sinks
        self.box("honey", (-ROOM, WALL - .020, 1.60), (ROOM, WALL, 1.64), .006, 1.2)
        self.box("walnut", (-ROOM, WALL - .014, 0), (ROOM, WALL, .12), .004, 1.2)
        self.box("walnut", (-ROOM, FRONT, 0), (ROOM, FRONT + .014, .12), .004, 1.2)
        self.panels()
        for y, power in ((LINE, 3000), (.95, 2200)):  # flat lamps over both aisles
            for x in (-1.6, 0, 1.6):
                self.box("strip", (x - .55, y - .12, HIGH - .012), (x + .55, y + .12, HIGH - .002), .002)
                self.box("steel", (x - .57, y - .14, HIGH - .006), (x + .57, y + .14, HIGH), .002)
                self.spot((x, y, HIGH - .03), power, 85, soft=.30, shadow=True)
        self.scan("wall_clock", (self.lay["side"] * SHELF, WALL, 2.16), 0, 1.0, {4: "jar"})

    def panels(self):
        """Boards on the lower half of the walls where the guests sit."""
        end, rng, wide = PASS - .10, np.random.default_rng(2), .115
        def board(lo, hi):
            self.box("honey", lo, hi, .0035, 1.0, tuple(rng.uniform(0, 1, 2)))
        for s in (-1, 1):
            far = s * ROOM
            for y in np.arange(FRONT, end - .02, wide):
                board((far, y, .12), (far - s * .016, min(y + wide - .0015, end), .98))
            self.box("walnut", (far, FRONT, .98), (far - s * .035, end, 1.02), .006, 1.2)
        for x in np.arange(-ROOM, ROOM - .02, wide):
            board((x, FRONT, .12), (min(x + wide - .0015, ROOM), FRONT + .016, .98))
        self.box("walnut", (-ROOM, FRONT, .98), (ROOM, FRONT + .035, 1.02), .006, 1.2)
        side = self.lay["side"]
        self.poster("poster_day", (side * .55, FRONT, 1.72), 0)
        self.poster("poster_dusk", (-side * 1.1, FRONT, 1.72), 0)
        self.poster("poster_menu", (side * ROOM, -2.95, 1.84), side)
        self.poster("poster_day", (-side * ROOM, -2.75, 1.68), -side)
        self.poster("poster_dusk", (side * ROOM, .55, 1.72), side)
        self.poster("poster_menu", (side * 2.13, WALL, 2.22), 2, .62)

    def poster(self, name, at, wall, size=1.0):
        """A printed picture, 60 cm wide and 80 cm high, in a wooden frame. `wall` is 0 in front, 2 at the back, and -1 or 1 at the sides."""
        turn = spin(z={0: math.pi, 2: 0, 1: -math.pi / 2, -1: math.pi / 2}[wall])
        a, b = .30 * size, .40 * size
        v = np.array([[-a, -.010, -b], [a, -.010, -b], [a, -.010, b], [-a, -.010, b]])
        self.add(name, put((v, np.tile([0., -1, 0], (4, 1)), np.array([[0., 1], [1, 1], [1, 0], [0, 0]]), np.array([[0, 1, 2], [0, 2, 3]])), at, turn))
        for half, mid in (((a + .022, .012, .012), (0, -.012, b + .010)), ((a + .022, .012, .012), (0, -.012, -b - .010)), ((.012, .012, b + .022), (a + .010, -.012, 0)), ((.012, .012, b + .022), (-a - .010, -.012, 0))):
            self.add("walnut", put(put(block(half, .003, 1.5), mid), at, turn))

    def stove(self, x):
        """A single stove of red enamel with a cast top, a rack for the pot, a door, and a guard with the lamp at the back."""
        y0, y1 = .04 - STOVE[1], .04 + STOVE[1]
        for a in (-.20, .20):
            for b in (y0 + .05, y1 - .05):
                self.add("steel", tube([(x + a, b, 0), (x + a, b, .11)], .017, 12))
        self.box("red_enamel", (x - STOVE[0] + .004, y0 + .004, .10), (x + STOVE[0] - .004, y1 - .004, .772), .014)
        self.box("stove_top", (x - STOVE[0], y0, .768), (x + STOVE[0], y1, .788), .006, 1.0, (x, 0))
        for a, b, r in ((0, 0, 1.0), (-.145, .150, .62), (.145, .150, .62)):  # the burners: a bowl of steel, a ring of brass, and a cap
            self.add("steel", put(lathe([(.068 * r, .0005), (.062 * r, .0035), (.050 * r, .0022), (.046 * r, .002)], 40), (x + a, b, .788)))
            self.add("brass", put(lathe([(.044 * r, 0), (.044 * r, .0045), (.036 * r, .0055), (0, .0055)], 36), (x + a, b, .788)))
            self.add("iron", put(lathe([(.037 * r, .0045), (.038 * r, .0070), (.034 * r, .0085), (0, .0088)], 36), (x + a, b, .788)))
        bar = lambda p, q: self.box("iron", (x + p[0], p[1], TOP - .0075), (x + q[0], q[1], TOP), .0028, 2.0, (p[0], p[1]))  # the grate of cast iron, on which the pots stand
        for b in (-.100, .066, .222):
            bar((-.222, b - .005), (.222, b + .005))
        for a in (-.217, -.075, .075, .217):
            bar((a - .005, -.105), (a + .005, .227))
        for a, b, r in ((0, 0, .072), (-.146, .145, .068), (.146, .145, .068)):  # the fingers that point to each burner
            for k in range(4):
                turn = k * math.pi / 2
                long = (r if k % 2 else abs(r)) * .62
                self.add("iron", put(block((long / 2, .0042, .0037), .0026, 2), (x + a + (r + .004 - long / 2) * math.cos(turn), b + (r + .012 - long / 2) * math.sin(turn), TOP - .0038), spin(z=turn)))
        for a in (-.217, .217):
            for b in (-.100, .222):
                self.add("rubber", tube([(x + a, b, .787), (x + a, b, .794)], .006, 10))
        self.add("steel", put(lathe([(.0285, 0), (.0345, .001), (.0350, .007), (.0320, .010), (.0285, .010)], 40), (x, BUTTON[0], .788)))  # the collar of the button
        self.box("dark_enamel", (x - .205, y0 - .006, .20), (x + .205, y0 + .004, .60), .006)  # the door
        self.box("dark_glass", (x - .13, y0 - .009, .30), (x + .13, y0 - .004, .50), .003)
        self.add("steel", tube([(x - .16, y0 - .035, .635), (x + .16, y0 - .035, .635)], .009, 14))
        for a in (-.14, .14):
            self.add("steel", tube([(x + a, y0, .635), (x + a, y0 - .035, .635)], .006, 10))
        self.box("steel", (x - STOVE[0] + .01, y0 - .005, .665), (x + STOVE[0] - .01, y0 + .004, .755), .004)  # the panel with the knobs
        for a in (-.15, -.05, .05, .15):
            self.add("black", put(lathe([(0, 0), (.020, 0), (.020, .016), (.016, .022), (0, .022)], 20), (x + a, y0 - .005, .71), spin(x=math.pi / 2)))
        self.box("steel", (x - STOVE[0], y1 - .03, .79), (x + STOVE[0], y1, TOP + .24), .006)  # the guard at the back
        self.dial(x)

    def dial(self, x):
        """The clock of a stove, on a post at its back. Its hand goes round once in six cooking times: one for cooking, five for staying warm."""
        y, z, r = DIAL
        a = self.lay["side"] * ASIDE
        face = spin(z=a) @ spin(x=math.pi / 2)  # open to the cook, and a little to the end of the aisle
        self.add("steel", tube([(x, y + .03, TOP + .20), (x, y + .03, z)], .010, 14))
        self.add("brass", put(lathe([(0, -.034), (r * .8, -.032), (r, -.022), (r + .006, -.010), (r + .006, .010), (r - .001, .014), (r - .004, .010)], 64), (x, y, z), face))
        p = np.linspace(0, 2 * math.pi, 65)
        rim = np.stack([x + (r - .002) * np.sin(p), np.full(65, y - .0085), z + (r - .002) * np.cos(p)], 1)
        k = np.arange(1, 65)
        flat = np.vstack([[x, y - .0085, z], rim]) - (x, y, z)
        self.add("dial_face", (flat @ spin(z=a).T + (x, y, z), np.tile([math.sin(a), -math.cos(a), 0], (66, 1)), np.vstack([[.5, .5], np.stack([.5 + .5 * np.sin(p), .5 - .5 * np.cos(p)], 1)]), np.stack([0 * k, k + 1, k], 1)))
        self.add("dome", put(lathe([(r - .002, .013), (r * .8, .0185), (r * .4, .0225), (0, .0235)], 48), (x, y, z), face))
        self.box("steel", (x - .030, y + .012, TOP + .20), (x + .030, y + .036, z - r * .55), .006)  # what holds it on the guard

    def wash(self, rng):
        """Along the wall: double sinks in cabinets of mint enamel, and tall fridges with round corners."""
        near, far = self.lay["side"] * (TALL[0] - TALL_SIZE[0]), -self.lay["side"] * ROOM
        self.box("lilac", (near, WALL - .022, SINK[2]), (far, WALL - .008, SINK[2] + .15), .0005)
        self.box("honey", (near, WALL - .026, SINK[2] + .15), (far, WALL - .008, SINK[2] + .165), .004, 1.2)
        for n, u in enumerate(SINKS):
            x, (half, deep, high) = self.lay["side"] * u, SINK
            y0, y1 = WALL - deep, WALL - .008
            for a in (-half + .07, half - .07):
                for b in (y0 + .06, y1 - .06):
                    self.add("brass", put(lathe([(.014, 0), (.020, .05), (.026, .09), (0, .09)], 20), (x + a, b, 0)))
            self.box("mint", (x - half + .01, y0 + .015, .09), (x + half - .01, y1, high - .19), .018)
            self.box("mint", (x - half + .01, y0 + .015, .30), (x + half - .01, y0 + .06, high - .03), .012)
            for s in (-1, 1):
                self.box("mint", (x + s * (half - .01), y0 + .02, .30), (x + s * (half - .04), y1, high - .03), .008)
            for a, b in ((-half + .035, -.008), (.008, half - .035)):  # two doors with a raised middle
                self.box("mint", (x + a, y0, .14), (x + b, y0 + .02, high - .085), .007, 1.0, (.3, a))
                self.box("mint", (x + a + .06, y0 - .006, .20), (x + b - .06, y0 + .006, high - .145), .005, 1.0, (a, .2))
                knob = x + (b - .035 if a < 0 else a + .035)
                self.add("brass", put(lathe([(0, .030), (.011, .027), (.014, .020), (.009, .010), (.006, 0)], 20), (knob, y0 + .001, .50), spin(x=math.pi / 2)))
            holes = ((x - .50, x - .05), (x + .05, x + .50))
            front, back = y0 + .075, y1 - .135
            for p, q in (((x - half, y0 - .012), (x + half, front)), ((x - half, back), (x + half, y1)), ((x - half, front), (holes[0][0], back)), ((holes[0][1], front), (holes[1][0], back)), ((holes[1][1], front), (x + half, back))):
                self.box("stone", (*p, high - .032), (*q, high), .006)
            for a, b in holes:  # the basins
                for p, q in (((a, front, high - .17), (a + .008, back, high - .004)), ((b - .008, front, high - .17), (b, back, high - .004)), ((a, front, high - .17), (b, front + .008, high - .004)), ((a, back - .008, high - .17), (b, back, high - .004)), ((a, front, high - .178), (b, back, high - .168))):
                    self.box("china", p, q, .004)
                mid = (a + b) / 2
                self.add("steel", put(lathe([(.028, 0), (.026, .004), (.020, .002), (0, .002)], 24), (mid, (front + back) / 2, high - .168)))
                up = y1 - .07
                self.add("chrome", put(lathe([(.030, 0), (.028, .010), (.016, .016), (.0135, .05)], 24), (mid, up, high)))
                self.add("chrome", tube(bend([(mid, up, high), (mid, up, high + .17), (mid, up - .03, high + .245), (mid, up - .09, high + .262), (mid, up - .14, high + .235), (mid, up - .155, high + .175)], 8), .0115, 18))
                self.add("chrome", tube([(mid + .05, up, high), (mid + .05, up, high + .045), (mid + .05, up, high + .05)], .011, 14), tube([(mid + .05, up, high + .045), (mid + .05, up - .055, high + .062)], .006, 12))
            if n == 1:  # a rack with washed plates, and a bottle of soap
                a, b, z = x + .27, y0 + .22, high + .012
                for s in (-1, 1):
                    self.add("chrome", tube([(a - .19, b + s * .11, z), (a + .19, b + s * .11, z)], .004, 10), tube([(a - .19, b + s * .11, z + .10), (a + .19, b + s * .11, z + .10)], .003, 10))
                    self.add("chrome", tube([(a + s * .19, b - .11, z), (a + s * .19, b + .11, z)], .004, 10), tube([(a + s * .19, b - .11, z + .10), (a + s * .19, b + .11, z + .10)], .003, 10))
                    for p in (-.11, .11):
                        self.add("chrome", tube([(a + s * .19, b + p, high), (a + s * .19, b + p, z + .10)], .003, 10))
                plate = lathe([(0, .004), (.055, .005), (.085, .013), (.096, .018), (.094, .020), (.055, .009), (0, .008)], 36)
                under = lathe([(.096, .018), (.085, .011), (.055, .002), (0, .002)], 36)
                for k in range(7):
                    p = (a - .15 + .045 * k, b, z + .095)
                    self.add("china", put(plate, p, spin(y=math.pi / 2 - .16 + rng.normal(0, .02))), put(under, p, spin(y=math.pi / 2 - .16)))
            if n != 1:
                a, b = x + rng.uniform(-.03, .03), y1 - .06
                self.add("herb", put(lathe([(.026, 0), (.030, .006), (.030, .10), (.024, .125), (.010, .135), (.010, .15)], 28), (a, b, high)))
                self.add("black", put(lathe([(.012, .148), (.012, .165), (.005, .168), (.005, .185), (0, .186)], 20), (a, b, high)), tube([(a, b, high + .182), (a, b - .035, high + .180)], .005, 10))
                top, edge = high + .003, y0 - .012
                self.add("towel", put(drape([(edge + .085, top), (edge + .045, top + .001), (edge + .012, top + .001), (edge - .003, top - .003), (edge - .0065, top - .015), (edge - .008, top - .08), (edge - .011, top - .19)], .13, n), (x + .28, 0, 0)))
        for n, u in enumerate(TALL):
            self.scan(("wicker_basket_01", "wooden_bowl_01")[n], (self.lay["side"] * u, WALL - .30, TALL_SIZE[2]), rng.uniform(0, 6))
            x, (half, deep, high) = self.lay["side"] * u, TALL_SIZE
            y0, y1 = WALL - deep, WALL - .02
            self.box("fridge", (x - half, y0 + .06, .07), (x + half, y1, high), .060)
            for low, top in ((.12, 1.13), (1.15, high - .012)):  # two doors
                self.box("fridge", (x - half + .004, y0, low), (x + half - .004, y0 + .075, top), .034, 1.0, (.2, low))
                self.box("rubber", (x - half + .012, y0 + .066, low + .01), (x + half - .012, y0 + .080, top - .01), .004)
            for low, top in ((.78, 1.06), (1.22, 1.44)):
                h = x - half + .075
                self.add("chrome", tube(bend([(h, y0 + .004, low), (h, y0 - .034, low + .018), (h, y0 - .044, (low + top) / 2), (h, y0 - .034, top - .018), (h, y0 + .004, top)], 8), .0095, 14))
            for a in (-half + .08, half - .08):
                for b in (y0 + .12, y1 - .08):
                    self.add("rubber", tube([(x + a, b, 0), (x + a, b, .075)], .022, 12))

    def prep(self, rng):
        """The two prep tables of sheet steel where the filled pots wait, and the shelf on the wall."""
        for what in ("prep", "prep2"):
            lo, hi = min(self.lay[what]) - .17, max(self.lay[what]) + .17
            self.box("steel", (lo, -.22, TOP - .022), (hi, .30, TOP), .004)
            self.box("steel", (lo, .288, TOP), (hi, .30, TOP + .09), .003)
            self.box("steel", (lo + .03, -.19, .20), (hi - .03, .27, .214), .003)
            for a in (lo + .035, hi - .035):
                for b in (-.185, .265):
                    self.add("steel", tube([(a, b, 0), (a, b, TOP - .02)], .019, 14))
                    self.add("rubber", tube([(a, b, 0), (a, b, .025)], .022, 14))
        lo, hi = self.lay["side"] * SHELF - .30, self.lay["side"] * SHELF + .30
        self.box("honey", (lo, WALL - .24, 1.40), (hi, WALL - .008, 1.425), .005, 1.5)  # the shelf on the wall
        for a in (lo + .08, hi - .08):
            self.box("iron", (a - .012, WALL - .20, 1.32), (a + .012, WALL - .008, 1.40), .003)

    def tools(self, rng):
        """What a used kitchen has on its walls: ladles and pans on a rail, jars on a shelf, and towels on the ovens."""
        lo, hi = self.lay["side"] * RAIL - .36, self.lay["side"] * RAIL + .36
        self.add("steel", tube([(lo, WALL - .05, 1.51), (hi, WALL - .05, 1.51)], .006, 12))
        for x in (lo + .02, hi - .02):
            self.add("steel", tube([(x, WALL, 1.51), (x, WALL - .05, 1.51)], .005, 10))
        for k, x in enumerate(np.linspace(lo + .07, hi - .07, 6)):
            long, lean = rng.uniform(.19, .25), rng.normal(0, .010)
            end = (x + lean, WALL - .045, 1.50 - long)
            self.add("steel", tube(bend([(x, WALL - .044, 1.50), (x, WALL - .05, 1.521), (x, WALL - .058, 1.50), (x, WALL - .046, 1.48), end], 5), .0032, 8))
            if k % 3 == 0:  # a ladle
                self.add("steel", put(lathe([(0, 0), (.018, .003), (.030, .014), (.034, .028), (.032, .028), (.028, .015), (.016, .006), (0, .003)], 28), (end[0], end[1] + .004, end[2] - .026)))
            elif k % 3 == 1:  # a turner with a flat blade
                self.add("steel", put(block((.030, .0012, .040), .001), (end[0], end[1], end[2] - .035)))
            else:  # a strainer spoon
                self.add("steel", put(lathe([(0, 0), (.036, .002), (.038, .006), (.036, .006), (0, .003)], 28), (end[0], end[1], end[2] - .034), spin(x=math.pi / 2)))
        self.box("walnut", (lo - .07, WALL - .17, 1.63), (hi + .07, WALL - .008, 1.652), .004, 1.5)
        for x in (lo, hi):
            self.box("iron", (x - .010, WALL - .14, 1.57), (x + .010, WALL - .008, 1.63), .003)
        for x, what in zip(np.linspace(lo - .01, hi + .01, 7), ("flour", "beans", "spice", "herb", "flour", "spice", "beans")):
            r, h, x, y = rng.uniform(.034, .041), rng.uniform(.11, .15), x + rng.normal(0, .005), WALL - .09 + rng.normal(0, .008)
            self.add(what, put(lathe([(0, .003), (r - .004, .003), (r - .004, h * .66), (r * .5, h * .70), (0, h * .71)], 24), (x, y, 1.652)))
            self.add("jar", put(lathe([(0, 0), (r, 0), (r, h - .012), (r - .006, h)], 28), (x, y, 1.652)))
            self.add("walnut", put(lathe([(0, 0), (r - .003, 0), (r - .003, .018), (0, .020)], 28), (x, y, 1.652 + h)))
        for n, x in enumerate(self.lay["stoves"][::2]):  # a towel over the handle of an oven
            b = .04 - STOVE[1] - .035
            self.add("towel", put(drape([(b + .018, .42), (b + .0155, .55), (b + .012, .630), (b + .006, .6445), (b, .6480), (b - .007, .6440), (b - .013, .628), (b - .016, .50), (b - .019, .345)], .15, 3 + n), (x + .05, 0, 0)))

    def fridge(self, rng):
        """A tall fridge with two doors of glass, as restaurants have. The door that slides is drawn in the simulated model."""
        lo, hi = fridge_ends(self.lay)
        y0, y1, mid, away = COOL_FRONT, ROW, (lo + hi) / 2, self.lay["away"]
        self.box("fridge", (lo, y0 + .01, .09), (hi, y1, TOP - .012), .020)
        self.box("steel", (lo + .005, y0, TOP - .014), (hi - .005, y1, TOP), .003)
        self.box("black", (lo + .05, y0 + .004, .13), (hi - .05, y0 + .012, .34), .003)  # the grille of the machine
        for z in np.linspace(.15, .32, 9):
            self.box("steel", (lo + .07, y0, z - .004), (hi - .07, y0 + .008, z + .004), .002)
        self.box("fridge", (lo, y0, 1.72), (hi, y1, COOL_HIGH), .045)
        self.box("ceiling", (lo + .02, ROW - .035, TOP), (hi - .02, ROW - .02, 1.72), .002)  # white inside
        wall, pane = (lo, hi - .03) if away < 0 else (hi - .03, lo)
        self.box("fridge", (wall, y0, TOP), (wall + .03, y1, 1.72), .004)
        self.box("glass", (pane + .012, y0 + .03, TOP + .03), (pane + .018, y1 - .03, 1.69), .002)  # the side towards the stoves
        for p, q in (((y0, TOP), (y0 + .035, 1.72)), ((y1 - .035, TOP), (y1, 1.72)), ((y0, TOP), (y1, TOP + .044)), ((y0, 1.676), (y1, 1.72))):
            self.box("black", (pane, p[0], p[1]), (pane + .03, q[0], q[1]), .003)
        self.box("steel", (lo + .03, -.08, 1.40), (hi - .03, ROW - .035, 1.415), .003)
        self.box("strip", (lo + .08, y0 + .05, 1.705), (hi - .08, y0 + .08, 1.718), .003)
        self.spot((mid, y0 + .12, 1.69), 420, 75, ".93 .97 1", shadow=False)
        a, b = sorted((mid, mid + away * (hi - lo) / 2))  # the half that stays shut
        self.box("glass", (a + .03, y0 + .008, TOP + .03), (b - .03, y0 + .014, 1.69), .002)
        for p, q in (((a, TOP), (a + .036, 1.72)), ((b - .036, TOP), (b, 1.72)), ((a, TOP), (b, TOP + .044)), ((a, 1.676), (b, 1.72))):
            self.box("black", (p[0], y0 + .002, p[1]), (q[0], y0 + .020, q[1]), .003)
        for x in (lo + .05, hi - .05):
            for y in (y0 + .06, y1 - .06):
                self.add("rubber", tube([(x, y, 0), (x, y, .09)], .025, 12))
        for k in range(5):  # what a kitchen keeps cold, on the upper shelf and behind the shut door
            self.scan("food_apple_01", (lo + .12 + .085 * k, .14 + rng.normal(0, .02), 1.415), rng.uniform(0, 6))
        self.scan("yellow_onion", (hi - .30, .12, 1.415), rng.uniform(0, 6))
        self.scan("yellow_onion", (hi - .20, .16, 1.415), rng.uniform(0, 6))
        self.scan("jug_01", (mid + away * .36, .14, TOP), rng.uniform(0, 6))
        for k, (u, v, z) in enumerate(((.13, .10, 0), (.13, .10, .078), (.25, .20, 0))):  # boxes with lids
            x = mid + away * u
            self.box("jar", (x - .055, v - .075, TOP + z), (x + .055, v + .075, TOP + z + .062), .010)
            self.box(("herb", "orange", "jar_milk")[k], (x - .050, v - .070, TOP + z + .003), (x + .050, v + .070, TOP + z + .046), .010)
            self.box("fridge", (x - .058, v - .078, TOP + z + .062), (x + .058, v + .078, TOP + z + .076), .005)

    def partition(self):
        """The low wall of oak with posts and panes of glass, and in it the serving window with its shelf."""
        y = PASS - .04
        lo, hi = min(self.lay["counter"]) - .30, max(self.lay["counter"]) + .30
        gap = doorway(self.lay)
        for a, b in ((-ROOM, gap[0] + .04), (gap[1] - .04, ROOM)):
            self.box("honey", (a, y - .045, 0), (b, y + .045, TOP - .02), .006, 1.3)
            self.box("walnut", (a, y - .052, 0), (b, y + .052, .12), .005, 1.3, (.4, .2))
            self.box("wood_table_001", (a, y - .065, TOP - .024), (b, y + .065, TOP), .006, 1.0)
            edges = np.linspace(a + .03, b - .03, max(round((b - a) / .46), 1) + 1)
            for s in (-1, 1):  # frames around panels with slanted edges
                face = lambda z0, z1, x0, x1, shift: self.box("honey", (x0, y + s * .040, z0), (x1, y + s * .060, z1), .003, 1.2, shift)
                face(.12, .20, a + .005, b - .005, (.2, .7)); face(.69, .775, a + .005, b - .005, (.6, .1))
                for c in edges:
                    face(.20, .69, c - .035, c + .035, (c, .4))
                for c, d in zip(edges, edges[1:]):
                    if d - c > .16:
                        m, h = ((c + d) / 2, y + s * .047, .445), ((d - c) / 2 - .055, .0085, .225)
                        self.add("honey", put(block(h, .008, 1.1, (c * 1.7, d)), m))
        self.box("wood_table_001", (lo, y - .20, TOP - .03), (hi, y + .20, TOP), .008, 1.0, (.2, .5))  # the shelf of the serving window
        for x in (lo + .12, (lo + hi) / 2, hi - .12):
            for s in (-1, 1):
                self.box("iron", (x - .012, y + s * .05, TOP - .16), (x + .012, y + s * .19, TOP - .03), .003)
        stand = posts(self.lay)
        for x in stand:
            self.box("honey", (x - .04, y - .04, 0 if x in gap else TOP), (x + .04, y + .04, 2.0), .008, 1.3, (x, 0))
        self.box("honey", (-ROOM, y - .05, 2.0), (ROOM, y + .05, 2.09), .008, 1.3, (.1, .6))
        self.add("honey", put(arch(gap[1] - gap[0] - .07, 1.52, 2.002, .05, .40, 1.3), ((gap[0] + gap[1]) / 2, y, 0)))
        wide = (hi - lo) / ARCHES  # arches over the window, and a mat of cork for each pot
        for k in range(ARCHES):
            self.add("honey", put(arch(wide, 1.50, 2.002, .045, .34, 1.3), (lo + wide * (k + .5), y, 0)))
            self.add("walnut", put(ring(wide, 1.50, .34), (lo + wide * (k + .5), y, 0)))
        for x in self.lay["counter"]:
            self.add("cork", put(lathe([(.074, 0), (.074, .0008), (0, .0008)], 40), (x, PASS, TOP)))
        for a, b in zip(stand, stand[1:]):
            if not (a >= lo - .05 and b <= hi + .05) and (a, b) != gap:
                self.box("glass", (a + .04, y - .004, TOP + .03), (b - .04, y + .004, 1.98), .002)
                self.box("honey", (a + .04, y - .02, TOP), (b - .04, y + .02, TOP + .03), .004, 1.3)
        for x in (lo + (hi - lo) * .163, lo + (hi - lo) * .837):  # two copper lamps before the window
            y = PASS - .22
            self.add("black", tube([(x, y, HIGH), (x, y, 2.11)], .004, 8))
            self.add("copper", put(lathe([(.014, .095), (.026, .08), (.080, .012), (.088, 0), (.092, 0), (.085, .015), (.030, .085), (.018, .10)], 32), (x, y, 2.02)))
            self.add("bulb", put(lathe([(0, 0), (.020, .006), (.030, .026), (.026, .046), (.014, .066), (0, .072)], 24), (x, y, 2.008)))
            self.spot((x, y, 2.0), 2300, 62, "1 .74 .46", soft=.05)

    def guests(self, rng):
        """Where the guests sit, behind the partition: round tables with cloths to the floor side, and lamps above."""
        side = self.lay["side"]
        seats = [(side * (ROOM - .36), -2.75 + d) for d in (-.6, 0, .6)]  # chairs, and the counter of the till
        for n, (tx, ty) in enumerate(((side * .55, -3.55), (-side * 1.75, -3.35), (side * 2.05, -4.45))):
            self.scan("round_wooden_table_01", (tx, ty, 0), rng.uniform(0, 6), .72, {1: "wood_table_001"})
            high = max(float((part[0] * .72)[:, 2].max()) for part in scans("round_wooden_table_01"))
            wide = max(float(np.abs(part[0] * .72)[:, 0].max()) for part in scans("round_wooden_table_01"))
            self.add(("cloth_plum", "cloth_rose", "cloth_plum")[n], put(cloth(wide + .006, .20, 13, n), (tx, ty, high + .003)))
            places = lambda start: [(tx + .86 * math.cos(start + 2 * math.pi * k / 3), ty + .86 * math.sin(start + 2 * math.pi * k / 3)) for k in range(3)]
            space = lambda start: min(min(math.dist(p, q) for q in seats) - 3 * max(0, abs(p[0]) - ROOM + .38) - 3 * max(0, FRONT + .38 - p[1]) for p in places(start))
            start = max((rng.uniform(0, 2.1) for _ in range(40)), key=space)  # turned so that no chair stands in another one or in a wall
            seats += places(start)
            for k in range(3):
                a = start + 2 * math.pi * k / 3
                self.scan("dining_chair_02", (*places(start)[k], 0), a + math.pi / 2 + rng.normal(0, .12))
                self.add("china", put(lathe([(0, .004), (.060, .005), (.095, .014), (.108, .019), (.106, .021), (.060, .009), (0, .008)], 40), (tx + .33 * math.cos(a), ty + .33 * math.sin(a), high + .003)))
            self.scan("hanging_industrial_lamp", (tx, ty, HIGH), rng.uniform(0, 6), .66, {1: "bulb_soft"})
            low = .66 * min(float(part[0][:, 2].min()) for part in scans("hanging_industrial_lamp"))
            self.spot((tx, ty, HIGH + low - .03), 2400, 78, "1 .90 .76", soft=.12)
        for x in (-1.5, 1.5):  # flat lamps near the partition
            self.box("strip", (x - .55, -2.32, HIGH - .012), (x + .55, -2.08, HIGH - .002), .002)
            self.box("steel", (x - .57, -2.34, HIGH - .006), (x + .57, -2.06, HIGH), .002)
            self.spot((x, -2.20, HIGH - .03), 3000, 85, soft=.30)
        for x in (-1.5, 1.5):  # and over the tables
            self.box("strip", (x - .55, -4.02, HIGH - .012), (x + .55, -3.78, HIGH - .002), .002)
            self.box("steel", (x - .57, -4.04, HIGH - .006), (x + .57, -3.76, HIGH), .002)
            self.spot((x, -3.90, HIGH - .03), 2400, 85, soft=.30, shadow=False)

    def till(self, rng):
        """Beside the doorway: a counter with a till, and across the room a fridge with cold drinks."""
        side = self.lay["side"]
        x, y = side * (ROOM - .36), -2.75
        self.box("walnut", (x - .28, y - .75, .04), (x + .28, y + .75, .90), .010, 1.3)
        self.box("honey", (x - .34, y - .81, .90), (x + .34, y + .81, .94), .012, 1.0)
        for k in range(3):
            self.box("walnut", (x - side * .285 - .006, y - .68 + .48 * k, .14), (x - side * .285 + .006, y - .28 + .48 * k, .80), .005, 1.3, (k, 0))
        z, lean = .94, spin(y=side * .30)  # a till with a screen for the cashier, its printer, and a small one for the guest
        self.box("black", (x - .15, y - .20, z), (x + .17, y + .22, z + .10), .008)  # the drawer
        self.box("steel", (x - side * .152 - .004, y - .17, z + .030), (x - side * .152 + .004, y + .19, z + .036), .002)
        self.add("black", put(block((.075, .10, .010), .006), (x, y, z + .11)), put(block((.016, .035, .09), .008), (x, y, z + .19)))
        self.add("black", put(block((.014, .175, .115), .009), (x, y, z + .31), lean))
        self.add("dark_glass", put(block((.002, .160, .100), .001), np.array((x, y, z + .31)) + lean @ np.array((side * .0145, 0, 0)), lean))
        self.add("black", put(block((.008, .075, .035), .005), (x - side * .035, y, z + .40)))
        self.box("black", (x - .075, y + .30, z), (x + .075, y + .43, z + .125), .012)
        self.box("china", (x - .02, y + .325, z + .124), (x - .018, y + .405, z + .165), .0008)
        self.add("china", put(lathe([(0, .004), (.045, .005), (.075, .012), (.073, .014), (.045, .008), (0, .007)], 36), (x, y - .45, z)))
        x, y = -side * (ROOM - .42), -4.86  # a fridge with glass and bottles, as it stands in every small restaurant
        self.box("black", (x - .33, y + .29, .02), (x + .33, y - .30, .22), .008)
        for p, q in (((x - .33, y + .27), (x - .30, y - .30)), ((x + .30, y + .27), (x + .33, y - .30)), ((x - .33, y - .27), (x + .33, y - .30))):
            self.box("drinks", (*p, .22), (*q, 1.72), .005)
        self.box("drinks", (x - .33, y + .29, 1.70), (x + .33, y - .30, 1.86), .012)
        self.box("glass", (x - .27, y + .283, .28), (x + .27, y + .277, 1.66), .001)
        for p, q in (((x - .32, .22), (x - .265, 1.70)), ((x + .265, .22), (x + .32, 1.70)), ((x - .32, .22), (x + .32, .28)), ((x - .32, 1.65), (x + .32, 1.70))):
            self.box("black", (p[0], y + .30, p[1]), (q[0], y + .265, q[1]), .005)
        self.add("chrome", tube([(x + .29, y + .33, .80), (x + .29, y + .33, 1.20)], .009, 14))
        for a in (.82, 1.18):
            self.add("chrome", tube([(x + .29, y + .33, a), (x + .29, y + .29, a)], .006, 10))
        shapes = ([(0, .002), (.028, 0), (.031, .006), (.031, .135), (.026, .165), (.013, .205), (.012, .232), (0, .233)], [(0, .002), (.030, 0), (.033, .006), (.031, .060), (.033, .110), (.024, .150), (.014, .175), (.013, .200), (0, .201)],
                  [(0, .002), (.026, 0), (.028, .005), (.028, .160), (.022, .190), (.012, .225), (.0115, .255), (0, .256)])
        for r, low in enumerate((.24, .56, .88, 1.20)):
            self.box("steel", (x - .30, y - .27, low - .008), (x + .30, y + .24, low), .002)
            for i in range(7):
                for j in range(2):
                    what = (i // 2 + 2 * r) % 4
                    line, p = np.array(shapes[what % 3]), (x - .234 + .078 * i + rng.normal(0, .004), y + .19 - .09 * j + rng.normal(0, .005), low)
                    inside, top = line * (.90, 1), line[-1, 1]
                    full = rng.uniform(.74, .80) * top
                    inside = np.vstack([inside[inside[:, 1] < full - .004], [np.interp(full, line[1:-1, 1], line[1:-1, 0]) * .9, full], [0, full + .0005]])
                    self.add(("cola", "orange", "lemon", "herb")[what], put(lathe(inside, 20), p))
                    self.add("bottle", put(lathe(line, 24), p))
                    mid = line[3, 0] + .0008
                    self.add(("label_red", "label", "label", "label_red")[what], put(lathe([(mid, .052), (mid, .098)], 24), p))
                    self.add(("steel", "glaze", "brass", "steel")[what], put(lathe([(.0145, top - .006), (.0145, top + .008), (0, top + .009)], 20), p))
        self.spot((x, y + .20, 1.66), 260, 75, ".95 .98 1", shadow=False)

    def xml(self):
        """The model file and the mesh files in it, as bytes."""
        files, mesh, geoms = {}, [], []
        for name, parts in self.shapes.items():
            files[f"{name}.msh"] = pack(join(parts))
            mesh.append(f'<mesh name="{name}" file="{name}.msh" inertia="shell"/>')
            geoms.append(f'<geom name="{name}" type="mesh" mesh="{name}" material="{name}" contype="0" conaffinity="0"/>')
        numbers = "".join(f'<numeric name="filament.{k}" data="{v}"/>' for k, v in CAMERA.items())
        return f'''<mujoco><statistic center="0 -1 1" extent="8"/><custom>{numbers}</custom>
          <visual><headlight active="0"/><map znear=".004" zfar="30"/><global offwidth="1920" offheight="1080"/><quality shadowsize="4096"/></visual>
          <asset><texture name="sky" type="skybox" builtin="flat" width="1024" height="1024"/>{scanned(SURFACES + MADE + MODELS)}{plain(PLAIN)}{"".join(mesh)}</asset>
          <worldbody><light name="air" type="image" texture="sky" intensity="{AIR}"/>{"".join(self.lights)}{"".join(geoms)}</worldbody></mujoco>''', files


class Stage:
    """Draws a world with the room around it."""

    def __init__(self, world, graphics="OPENGL"):
        self.world = world
        scene, files = Kitchen(world.lay).xml()
        self.m = mujoco.MjModel.from_xml_string(scene, files)
        fill(self.m)
        self.d = mujoco.MjData(self.m)
        mujoco.mj_forward(self.m, self.d)
        config = mjrf.ContextConfig()
        config.graphics_api = getattr(mjrf.GraphicsApi, f"GRAPHICS_API_{graphics}")
        self.ctx = mjrf.Context(config)
        self.scene = self.ctx.create_scene(mjrf.SceneParams())
        self.scene.configure_from_model(self.m)
        self.room = self.parts(self.m)
        self.room_lights = mjrf.ModelLights(self.scene, self.room[0])
        self.robot = self.parts(world.m)
        self.targets, self.see = {}, mujoco.MjvScene(world.m, 4000)

    def parts(self, m):
        held = mjrf.ModelResources(self.ctx, m)
        shown = mjrf.ModelRenderables(self.scene, held)
        if m is not self.m:
            see = mujoco.MjvOption()
            see.geomgroup[:], see.sitegroup[:] = (0, 0, 1, 0, 0, 0), 0
            shown.set_options(see)
        return held, shown

    def target(self, wide, high):
        if (wide, high) not in self.targets:
            config = mjrf.RenderTargetConfig()
            config.color_format = mjrf.PixelFormat.PIXEL_FORMAT_RGB8
            target = self.ctx.create_render_target(config)
            target.resize(wide, high)
            picture = np.zeros((high, wide, 3), np.uint8)
            read = mjrf.ReadRequest(target=target)
            read.set_buffer(picture)
            self.targets[wide, high] = target, read, picture
        return self.targets[wide, high]

    def signs(self, img, eye):
        """Writes over every stove what it cooks and how long that takes, and over every dish in the window its portions, as the game does. Our own letters and colors."""
        from PIL import Image, ImageDraw, ImageFont
        high, wide = img.shape[:2]
        pos, ahead, up = (np.array(v, float) for v in (eye.pos, eye.forward, eye.up))
        right, size = np.cross(ahead, up), max(round(high / 44), 9)
        font, small = ImageFont.load_default(size), ImageFont.load_default(round(size * .86))
        out = Image.fromarray(img).convert("RGBA")
        over = Image.new("RGBA", out.size)
        d = ImageDraw.Draw(over)
        w, tags = self.world, []
        for s, sign in enumerate(w.signs):
            if sign:
                tags.append((np.array((w.lay["stoves"][s], DIAL[0], DIAL[1] + DIAL[2] + .05)) - pos, sign))
        for i, name, state, count in w.portions:
            tags.append((w.d.xpos[w.pot[i]] + (0, 0, .24) - pos, (name, state, count)))
        taken = []
        for n, (v, (name, state, left)) in sorted(enumerate(tags), key=lambda tag: tag[1][0] @ ahead):  # the near ones first, and the far ones move up to stay free
            deep, cooks = v @ ahead, n < len(tags) - len(w.portions)
            if deep < .3:
                continue
            zoom = high / 2 / eye.frustum_top * eye.frustum_near
            x, y = wide / 2 + v @ right / deep * zoom, high / 2 - v @ up / deep * zoom
            color = {"raw": (150, 190, 236), "warm": (164, 216, 150)}.get(state if cooks or state == "warm" else "", (236, 150, 130))
            if cooks:
                text, tall = {"raw": f"ready in {math.ceil(left)} s", "warm": f"cold in {math.ceil(left)} s", "cold": "cold"}[state], 2.55 * size
                half = max(d.textlength(name, font), d.textlength(text, small)) / 2 + .55 * size
            else:  # one line for a dish in the window
                name, text, tall = name + " ", f"{left} portions", 1.45 * size
                half = (d.textlength(name, font) + d.textlength(text, small)) / 2 + .5 * size
            for a, b, c, e in sorted(taken, key=lambda box: -box[3]):
                if x - half < c and x + half > a and y > b - 3 and y - tall < e + 3:
                    y = b - 3
            if not (half < x < wide - half and tall + 4 < y < high):
                continue
            taken.append((x - half, y - tall, x + half, y))
            d.rounded_rectangle((x - half, y - tall, x + half, y), .45 * size, (28, 26, 24, 205), (*color, 255), max(size // 9, 1))
            if cooks:
                d.text((x, y - 1.80 * size), name, (244, 240, 230, 255), font, "mm")
                d.text((x, y - .75 * size), text, (*color, 255), small, "mm")
            else:
                d.text((x - half + .5 * size, y - tall / 2), name, (244, 240, 230, 255), font, "lm")
                d.text((x + half - .5 * size, y - tall / 2), text, (*color, 255), small, "rm")
        return np.asarray(Image.alpha_composite(out, over).convert("RGB"))

    def picture(self, camera, wide=1280, high=720, signs=True):
        """An image from a camera of the world, by name, or from a free camera. It is drawn twice as fine, so that edges are smooth."""
        shown, size = signs and camera != "wrist", (wide, high)
        wide, high = 2 * wide, 2 * high
        w = self.world
        if isinstance(camera, str):
            free, camera = camera, mujoco.MjvCamera()
            camera.type, camera.fixedcamid = mujoco.mjtCamera.mjCAMERA_FIXED, w.m.camera(free).id
        target, read, out = self.target(wide, high)
        self.room_lights.update(self.d)
        self.room[1].update(self.d)
        self.robot[1].update(w.d)
        mujoco.mjv_updateCamera(w.m, w.d, camera, self.see)
        eye = mujoco.mjv_averageCamera(self.see.camera[0], self.see.camera[1])
        ask = mjrf.RenderRequest()
        ask.scene, ask.target = self.scene, target
        ask.camera = mjrf.Camera(pos=eye.pos, forward=eye.forward, up=eye.up, frustum_bottom=eye.frustum_bottom, frustum_top=eye.frustum_top, frustum_near=eye.frustum_near,
                                 frustum_far=100 * eye.frustum_far, frustum_center=eye.frustum_center, frustum_width=eye.frustum_width, orthographic=eye.orthographic)
        ask.viewport.left = ask.viewport.bottom = 0
        ask.viewport.width, ask.viewport.height = wide, high
        ask.draw_mode, ask.post_processing, ask.reflections, ask.shadows, ask.skybox, ask.haze = mjrf.DrawMode.DRAW_MODE_DEFAULT, True, False, True, False, False
        self.ctx.wait_for_frame(self.ctx.render([ask], [read]))
        fine = out.reshape(size[1], 2, size[0], 2, 3).astype(np.uint16).sum((1, 3))
        img = ((fine + 2) // 4).astype(np.uint8)
        return self.signs(img, eye) if shown else img

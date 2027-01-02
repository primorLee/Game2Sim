"""The inside of the ship: walls, doors, pipes, lamps, the reactor, and the housings of everything that the robots use."""

import math

import numpy as np

from env.look import CUT, GLOW, HIGH, LOW, TOP, Frame, Kit, Plain, materials
from env.scene import BUTTONS, CORE, DOOR, FURNITURE, LEFT, PLATE_Z, RIGHT, ROOMS, SIDE, TASKS, THICK, WALL_Y, WINDOW
from env.surfaces import SCREENS, SIGNS

HAT = (0.005, 0.118, 0.0)  # the top of the head of the robot, in the frame of its head, where y points up
PAINT = {"red": (0.62, 0.03, 0.03), "blue": (0.03, 0.10, 0.62), "green": (0.03, 0.36, 0.08), "yellow": (0.85, 0.58, 0.02)}
LAMPS = [(-1.6, 1.5), (-1.6, -1.5), (2.1, 1.5), (2.1, -1.5), (5.3, 1.6), (7.8, 1.6), (5.3, -1.6), (7.8, -1.6), (10.5, 1.5), (10.5, -1.5)]

BEACONS = [(0.6, 0.0), (6.5, 1.5), (6.5, -1.5), (10.4, 0.0)]


def dress(spec, plan):
    """Adds everything that can only be seen."""
    materials(spec)
    kit = Kit(spec)
    _floors(kit)
    _walls(kit)
    _doors(kit)
    _ceiling(kit)
    _core(kit)
    _furniture(kit)
    _pipes(kit)
    _stations(kit, plan)
    kit.done()
    _lights(spec)


def hat(spec, robot, colour):
    """A hard hat in the color of the crew member, on top of the head of its robot."""
    name = f"hat {colour}"
    spec.add_material(name=name, rgba=[*PAINT[colour], 1], metallic=0, roughness=0.28)
    kit, at = Kit(spec, prefix=f"{colour} "), Plain(HAT)
    at.turn = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    shell = [(0.118 * math.cos(t), 0.012 + 0.098 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 12)]
    kit.turned(name, at, [(0.118, -0.002), (0.142, -0.006), (0.146, 0.0), (0.142, 0.005), (0.121, 0.012), *shell], soft=50, body=robot, group=1)
    for off in (-0.035, 0.0, 0.035):  # the ridges
        line = [at.point([0.121 * math.cos(t) * (1 - abs(off)), off, 0.012 + 0.103 * math.sin(t) * (1 - 1.5 * abs(off))]) for t in np.linspace(0.25, math.pi - 0.25, 15)]
        kit.tube(name, line, 0.009 if off == 0 else 0.006, sides=10, bend=0.01, body=robot, group=1)
    kit.block("black", at, (-0.05, -0.05, -0.05), (0.05, 0.05, 0.0), soft=0.01, body=robot, group=1)
    kit.done()


def _floors(kit):
    for name, x0, x1, y0, y1 in (("deck", LEFT, ROOMS[0], -WALL_Y, WALL_Y), ("control floor", *ROOMS, 0, WALL_Y), ("power floor", *ROOMS, -WALL_Y, 0), ("mess floor", ROOMS[1], RIGHT, -WALL_Y, WALL_Y)):
        kit.add(name, [[x0, y0, 0], [x1, y0, 0], [x1, y1, 0], [x0, y1, 0]], [[0, 0, 1]] * 4, [[0, 1], [1, 1], [1, 0], [0, 0]], [[0, 1, 2], [0, 2, 3]])
    ground = Plain()
    for x in ROOMS:
        for side in (1, -1):
            kit.block("stripes", ground, (x - THICK - 0.02, side * DOOR[0], -0.02), (x + THICK + 0.02, side * DOOR[1], 0.004), soft=0.003)
    sky = SCREENS["space"]  # only the view from above shows what is around the ship
    for k in range(3):
        kit.sheet("window", Plain((LEFT - 6 + 9 * k, -9, -0.6)), (0, 0), (9, 18), picture=(sky[0], sky[1], sky[0] + 480, sky[1] + 960))
    kit.block("dark", ground, (LEFT - 0.16, -WALL_Y - 0.16, -0.5), (WINDOW + 0.16, WALL_Y + 0.16, -0.01), soft=0.05)


def _cover(kit, frame, start, end, lower="lower", upper="wall", ribs=(), gaps=(), top=TOP):
    """One side of a wall, from a base of steel to the ceiling. `gaps` are stretches without the bumper rail."""
    kit.sheet(lower, frame, (start, 0), (end, 0.62))
    kit.sheet(upper, frame, (start, 0.62), (end, CUT))
    if top > CUT:
        kit.sheet(upper, frame, (start, CUT), (end, top), group=HIGH)
    kit.block("dark", frame, (start, 0, 0), (end, 0.11, 0.018))
    kit.block("steel", frame, (start, 0.605, 0), (end, 0.635, 0.012), soft=0.004)
    free, at = [], start
    for low, high in sorted(gaps):
        free.append((at, low))
        at = high
    for low, high in (*free, (at, end)):
        if high - low > 0.1:
            kit.block("rubber", frame, (low + 0.02, 0.40, 0), (high - 0.02, 0.50, 0.035), soft=0.014)
            kit.block("glow cyan" if upper == "wall" else "glow amber", frame, (low + 0.04, CUT - 0.035, 0), (high - 0.04, CUT - 0.02, 0.012), soft=0.003)
    for rib in ribs:
        for low, high, group in ((0, CUT, LOW), (CUT, top, HIGH)):
            if high > low:
                kit.block("dark", frame, (rib - 0.07, low, 0), (rib + 0.07, high, 0.055), soft=0.012, group=group)
                kit.block("steel", frame, (rib - 0.028, low, 0.05), (rib + 0.028, high, 0.066), soft=0.005, group=group)
        for height in (0.2, 0.75, 1.25, 1.6, 2.2):
            for off in (-0.05, 0.05):
                kit.turned("steel", Frame(frame.point((rib + off, height, 0.054)), frame.turn[:, 2]), [(0.011, 0), (0.011, 0.004), (0.006, 0.008), (0, 0.008)], sides=10, group=LOW if height < CUT else HIGH)


def _walls(kit):
    for side in (1, -1):
        frame = Frame((0, side * WALL_Y, 0), (0, -side, 0))
        flip = lambda a, b: tuple(sorted((side * a, side * b)))
        for a, b, ribs, colors in ((LEFT, ROOMS[0], (-2.0, 1.1, 2.55), ("lower", "wall")), (*ROOMS, (), ("lower", "cream wall") if side > 0 else ("orange wall", "wall")), (ROOMS[1], RIGHT, (), ("lower", "cream wall"))):
            _cover(kit, frame, *flip(a, b), *colors, ribs=[side * r for r in ribs])
    _cover(kit, Frame((LEFT, 0, 0), (1, 0, 0)), -WALL_Y, WALL_Y, ribs=(-1.15, 1.15))
    for side in (1, -1):  # both sides of the wall between the rooms
        _cover(kit, Frame((0, side * THICK, 0), (0, side, 0)), *sorted((-side * ROOMS[0], -side * ROOMS[1])), *(("lower", "cream wall") if side > 0 else ("orange wall", "wall")), ribs=[-side * 6.5])
    for x in ROOMS:
        for out in (1, -1):
            frame = Frame((x + out * THICK, 0, 0), (out, 0, 0))
            for low, high in ((DOOR[1], WALL_Y), (-DOOR[0], DOOR[0]), (-WALL_Y, -DOOR[1])):
                _cover(kit, frame, low, high)
            kit.sheet("wall", frame, (-DOOR[1], 2.12), (-DOOR[0], TOP), group=HIGH)
            kit.sheet("wall", frame, (DOOR[0], 2.12), (DOOR[1], TOP), group=HIGH)
    ground = Plain()  # the cut, which only the view from above shows
    for low, high in [((LEFT - 0.16, side * WALL_Y), (RIGHT + 0.75, side * (WALL_Y + 0.16))) for side in (1, -1)] + [((LEFT - 0.16, -WALL_Y), (LEFT, WALL_Y)), ((ROOMS[0], -THICK), (ROOMS[1], THICK))] + [
            ((x - THICK, side * a), (x + THICK, side * b)) for x in ROOMS for side in (1, -1) for a, b in ((0, DOOR[0]), (DOOR[1], WALL_Y))]:
        kit.block("dark", ground, (*low, CUT - 0.05), (*high, CUT), soft=0.004)
    _window(kit)


def _window(kit):
    """The counter of the mess hall, and a window behind it."""
    ground, back = Plain(), Frame((WINDOW, 0, 0), (-1, 0, 0))
    kit.block("blue", ground, (RIGHT + 0.03, -WALL_Y, 0.1), (WINDOW, WALL_Y, 0.94), soft=0.01)
    kit.block("dark", ground, (RIGHT + 0.07, -WALL_Y, 0), (WINDOW, WALL_Y, 0.1))
    kit.block("steel", ground, (RIGHT, -WALL_Y, 0.94), (WINDOW, WALL_Y, 1.0), soft=0.012)
    for y in np.arange(-2.5, 2.6, 1.0):
        kit.block("dark", ground, (RIGHT + 0.022, y - 0.485, 0.14), (RIGHT + 0.04, y + 0.485, 0.90), soft=0.008)
        kit.block("cream", ground, (RIGHT + 0.012, y - 0.47, 0.155), (RIGHT + 0.034, y + 0.47, 0.885), soft=0.008)
        kit.tube("steel", [(RIGHT + 0.012, y - 0.12, 0.80), (RIGHT - 0.022, y - 0.12, 0.80), (RIGHT - 0.022, y + 0.12, 0.80), (RIGHT + 0.012, y + 0.12, 0.80)], 0.007, bend=0.015)
    for group, low, high in ((LOW, 1.0, CUT), (HIGH, CUT, TOP)):
        top = min(high, 2.15)
        u0, v0, u1, v1 = SCREENS["space"]
        part = lambda z: v1 - (z - 1.05) / 1.10 * (v1 - v0) * 0.94
        kit.sheet("window", back, (-2.3, max(low, 1.05)), (2.3, top), out=-0.05, picture=(u0, part(top), u1, part(max(low, 1.05))), group=group)
        for y in (-2.38, -0.8, 0.8, 2.38):
            kit.block("steel", back, (y - 0.06, low, -0.06), (y + 0.06, high, 0.03), soft=0.015, group=group)
        for y in (-2.72, 2.72):
            kit.block("wall", back, (y - 0.3, low, -0.06), (y + 0.3, high, 0.0), group=group)
    kit.block("steel", back, (-2.44, 2.12, -0.06), (2.44, 2.22, 0.03), soft=0.015, group=HIGH)
    kit.block("wall", back, (-WALL_Y, 2.2, -0.06), (WALL_Y, TOP, 0), group=HIGH)
    for side in (1, -1):  # the two short walls beside the counter
        kit.sheet("cream wall", Frame((0, side * WALL_Y, 0), (0, -side, 0)), (min(side * RIGHT, side * WINDOW), 0.9), (max(side * RIGHT, side * WINDOW), CUT))
        kit.sheet("cream wall", Frame((0, side * WALL_Y, 0), (0, -side, 0)), (min(side * RIGHT, side * WINDOW), CUT), (max(side * RIGHT, side * WINDOW), TOP), group=HIGH)
    # what the crew left on the counter
    kit.block("dark", ground, (12.18, 1.75, 1.0), (12.52, 2.15, 1.34), soft=0.02)
    kit.block("steel", ground, (12.14, 1.80, 1.0), (12.20, 2.10, 1.03), soft=0.008)
    kit.block("steel", ground, (12.165, 1.78, 1.22), (12.19, 2.12, 1.32), soft=0.008)
    kit.block("glow green", ground, (12.158, 2.04, 1.26), (12.167, 2.06, 1.28), soft=0.002)
    mug = [(0.030, 0), (0.037, 0.006), (0.040, 0.095), (0.037, 0.097), (0.034, 0.092), (0.031, 0.012), (0, 0.012)]
    for x, y, color in ((12.17, 1.94, "white"), (12.24, 1.30, "orange"), (12.30, 1.12, "white"), (12.22, -0.35, "white"), (12.36, -1.62, "orange")):
        kit.turned(color, Plain((x, y, 1.03 if y == 1.94 else 1.0)), mug, sides=28)
        kit.tube(color, [(x, y - 0.037, 1.02), (x, y - 0.066, 1.03), (x, y - 0.066, 1.07), (x, y - 0.037, 1.08)], 0.005, sides=8, bend=0.02)
    for x, y in ((12.3, 0.2), (12.28, -0.9)):
        kit.turned("steel", Plain((x, y, 1.0)), [(0.08, 0), (0.13, 0.012), (0.135, 0.02), (0.128, 0.018), (0.08, 0.007), (0, 0.007)], sides=40)
    kit.block("cream", ground, (12.2, -1.45, 1.0), (12.44, -1.15, 1.02), soft=0.004)
    kit.block("white", ground, (12.21, -1.44, 1.02), (12.43, -1.17, 1.035), soft=0.003)
    for k, color in enumerate(("steel", "orange", "steel", "cream")):
        kit.turned(color, Plain((12.42, -2.05 - 0.13 * k, 1.0)), [(0.045, 0), (0.05, 0.005), (0.05, 0.20), (0.03, 0.235), (0.022, 0.24), (0.022, 0.27), (0, 0.27)], sides=28)


def _doors(kit):
    names = {(0, 1): "control", (0, -1): "power", (1, 1): "control", (1, -1): "power"}
    for which, x in enumerate(ROOMS):
        for side in (1, -1):
            for y in DOOR:
                out = -1 if y == DOOR[0] else 1
                edge = side * (y + out * 0.012)
                deep = side * (y + out * 0.10)
                for low, high, group in ((0, CUT, LOW), (CUT, 2.12, HIGH)):
                    kit.block("orange", Plain(), (x - 0.095, min(edge, deep), low), (x + 0.095, max(edge, deep), high), soft=0.018, group=group)
                    kit.block("dark", Plain(), (x - 0.03, side * y - 0.006, low), (x + 0.03, side * y + 0.006, high), soft=0.004, group=group)
            kit.block("orange", Plain(), (x - 0.095, side * DOOR[0], 2.05), (x + 0.095, side * DOOR[1], 2.17), soft=0.018, group=HIGH)
            for out in (1, -1):
                frame = Frame((x + out * 0.075, side * 1.15, 0), (out, 0, 0))
                outside = (out < 0) == (which == 0)
                picture = SIGNS[names[which, side]] if outside else SIGNS["reactor" if which == 0 else "mess"]
                kit.block("dark", frame, (-0.37, 2.21, -0.01), (0.37, 2.37, 0.012), group=HIGH)
                kit.sheet("lit signs", frame, (-0.355, 2.22), (0.355, 2.36), out=0.013, picture=picture, group=HIGH)
                post = Frame((x + out * 0.096, side * (DOOR[1] + 0.056), 0), (out, 0, 0))
                kit.block("black", post, (-0.03, 1.02, 0), (0.03, 1.16, 0.014), soft=0.005)
                kit.block("glow green", post, (-0.016, 1.115, 0.012), (0.016, 1.135, 0.017), soft=0.002)
                kit.block("steel", post, (-0.016, 1.04, 0.012), (0.016, 1.09, 0.018), soft=0.003)


def _ceiling(kit):
    down = lambda x, y, z: Plain((x, y, z))
    kit.add("ceiling", [[LEFT, -WALL_Y, TOP], [WINDOW, -WALL_Y, TOP], [WINDOW, WALL_Y, TOP], [LEFT, WALL_Y, TOP]], [[0, 0, -1]] * 4,
            [[LEFT / 1.25, -WALL_Y / 1.25], [WINDOW / 1.25, -WALL_Y / 1.25], [WINDOW / 1.25, WALL_Y / 1.25], [LEFT / 1.25, WALL_Y / 1.25]], [[0, 2, 1], [0, 3, 2]], group=HIGH)
    for x in (-2.0, 0.3, 1.1, 2.9, 6.5, 9.6, 11.4):
        kit.block("dark", Plain(), (x - 0.06, -WALL_Y, TOP - 0.14), (x + 0.06, WALL_Y, TOP), soft=0.012, group=HIGH)
    for x, y in LAMPS:
        kit.block("dark", down(x, y, TOP - 0.11), (-0.52, -0.13, 0.03), (0.52, 0.13, 0.11), soft=0.02, group=HIGH)
        for off in (-0.06, 0.06):
            kit.block("glow amber" if y < 0 and ROOMS[0] < x < ROOMS[1] else "glow white", down(x, y, TOP - 0.11), (-0.48, off - 0.035, 0.018), (0.48, off + 0.035, 0.034), soft=0.006, group=HIGH)


def _core(kit):
    """The reactor: a glass column between a heavy base and a cap. The contact shape is a cylinder of 0.4 m."""
    at = Plain((*CORE[:2], 0))
    kit.turned("dark", at, [(0.40, 0), (0.40, 0.06), (0.385, 0.075), (0.385, 0.24), (0.36, 0.28), (0.33, 0.30), (0.33, 0.34), (0, 0.34)])
    for height, color in ((0.06, "steel"), (0.16, "orange"), (0.27, "steel")):
        kit.ring(color, at, 0.383, 0.014, height)
    kit.turned("glass", at, [(0.27, 0.34), (0.27, 1.12)], sides=56)
    kit.turned("plasma", at, [(0.02, 0.34), (0.085, 0.42), (0.06, 0.60), (0.10, 0.73), (0.06, 0.86), (0.085, 1.04), (0.02, 1.12)], soft=80)
    for height in (0.46, 0.60, 0.73, 0.86, 1.00):
        kit.ring("copper", at, 0.19, 0.014, height)
        for k in range(3):
            turn = 2 * math.pi * k / 3 + height * 2
            kit.tube("steel", [at.origin + [0.19 * math.cos(turn), 0.19 * math.sin(turn), height], at.origin + [0.32 * math.cos(turn), 0.32 * math.sin(turn), height]], 0.007, sides=8)
    for k in range(6):
        turn = math.pi * k / 3 + 0.3
        c, s = 0.325 * math.cos(turn), 0.325 * math.sin(turn)
        kit.tube("steel", [at.origin + [c, s, 0.30], at.origin + [c, s, 1.16]], 0.02)
    kit.turned("dark", at, [(0.33, 1.12), (0.385, 1.15), (0.385, 1.27), (0.34, 1.32), (0.24, 1.33), (0.24, 1.36), (0, 1.36)])
    kit.turned("dark", at, [(0.24, 1.3), (0.24, 1.75), (0.30, 1.80), (0.30, TOP)], group=HIGH)
    kit.ring("orange", at, 0.383, 0.014, 1.21)
    kit.ring("glow cyan", at, 0.29, 0.008, 1.335)
    for k in range(8):
        turn = 2 * math.pi * k / 8
        kit.turned("steel", Plain(at.origin + [0.19 * math.cos(turn), 0.19 * math.sin(turn), 1.36]), [(0.018, 0), (0.018, 0.012), (0, 0.016)], sides=6)


def _furniture(kit):
    """What stands on the floor. Each thing fills its contact shape in env/scene.py."""
    for name, (x0, y0, x1, y1, high) in FURNITURE.items():
        low, top = (x0, y0), (x1, y1)
        cx, cy, side = (x0 + x1) / 2, (y0 + y1) / 2, 1 if y0 + y1 > 0 else -1
        ground = Plain()
        face = Frame((cx, y0 if side > 0 else y1, 0), (0, -side, 0))  # the side that looks into the room
        half = (x1 - x0) / 2
        if name.startswith("tank"):
            r, at = half, Plain((cx, cy, 0))
            dome = [(r * 0.98 * math.cos(t), high - 0.16 + 0.15 * math.sin(t)) for t in np.linspace(0.15, math.pi / 2, 9)]
            kit.turned("cream", at, [(r * 0.9, 0.07), (r, 0.13), (r, high - 0.16), *dome], soft=50)
            kit.turned("dark", at, [(r, 0), (r, 0.06), (r * 0.9, 0.08)])
            for h in (0.30, 0.86):
                kit.turned("steel", at, [(r, h), (r + 0.006, h + 0.003), (r + 0.006, h + 0.037), (r, h + 0.04)])
            kit.turned("stripes", at, [(r + 0.003, 0.50), (r + 0.003, 0.60)])
            kit.turned("steel", Plain((cx, cy, high - 0.02)), [(0.05, 0), (0.05, 0.04), (0.03, 0.05), (0.03, 0.10), (0, 0.10)], sides=20)
        elif name.startswith("case"):
            kit.block("orange", ground, (*low, 0.03), (*top, high * 0.56), soft=0.03)
            kit.block("blue", ground, (x0 + 0.05, y0 + 0.04, high * 0.56), (x1 - 0.06, y1 - 0.05, high), soft=0.03)
            for h in (0.10, high * 0.56 - 0.07):
                kit.block("dark", ground, (x0 - 0.004, y0 - 0.004, h), (x1 + 0.004, y1 + 0.004, h + 0.03), soft=0.004)
            for off in (-0.12, 0.12):
                kit.block("steel", face, (off - 0.025, high * 0.56 - 0.12, 0), (off + 0.025, high * 0.56 - 0.03, 0.012), soft=0.004)
                kit.block("steel", face, (off - 0.025, high - 0.14, -0.045), (off + 0.025, high - 0.05, -0.03), soft=0.004)
            kit.sheet("signs", face, (-0.085, 0.13), (0.085, 0.232), out=0.002, picture=SIGNS["label"])
        elif name.startswith("bench"):
            kit.block("rubber", ground, (*low, high - 0.055), (*top, high), soft=0.022)
            kit.block("steel", ground, (x0 + 0.02, y0 + 0.02, high - 0.085), (x1 - 0.02, y1 - 0.02, high - 0.055), soft=0.005)
            for x in (x0 + 0.15, x1 - 0.15):
                kit.block("dark", ground, (x - 0.025, y0 + 0.05, 0.0), (x + 0.025, y1 - 0.05, high - 0.08), soft=0.008)
            kit.block("steel", ground, (x0 + 0.15, cy - 0.02, 0.12), (x1 - 0.15, cy + 0.02, 0.15), soft=0.005)
        else:  # the racks
            kit.block("dark", ground, (*low, 0.0), (*top, high), soft=0.012)
            warm = side < 0
            kit.block("black", face, (-half + 0.03, 0.10, 0), (half - 0.03, high - 0.04, 0.004), soft=0.002)
            kit.sheet("screens", face, (-half + 0.05, high - 0.24), (half - 0.05, high - 0.06), out=0.006, picture=SCREENS["power" if warm else "wave"])
            for k in range(8):
                h = 0.14 + 0.108 * k
                if h + 0.1 > high - 0.26:
                    break
                kit.block("steel" if k % 3 else "blue", face, (-half + 0.045, h, 0.003), (half - 0.045, h + 0.095, 0.014), soft=0.004)
                for m in range(5):
                    kit.block(("glow green", "glow amber", "glow cyan")[(k * 3 + m * 5) % 3 if (k + m) % 4 else 0], face, (-half + 0.07 + 0.022 * m, h + 0.062, 0.013), (-half + 0.08 + 0.022 * m, h + 0.070, 0.017), soft=0.001)
                for m in range(7):
                    kit.block("black", face, (0.02 + 0.03 * m, h + 0.02, 0.013), (0.038 + 0.03 * m, h + 0.075, 0.0155), soft=0.001)
                for off in (-half + 0.06, half - 0.06):
                    kit.turned("dark", Frame(face.point((off, h + 0.03, 0.013)), (0, -side, 0)), [(0.005, 0), (0.005, 0.003), (0, 0.003)], sides=8)


def _pipes(kit):
    x = LEFT + 0.09
    for side in (1, -1):  # from the tanks to the reactor, along the left wall
        for k, (height, color, r) in enumerate(((0.20, "steel", 0.035), (0.31, "copper", 0.022), (1.10, "orange", 0.030))):
            kit.tube(color, [(x + 0.03 * k, side * 2.35, height), (x + 0.03 * k, side * 0.42, height), (CORE[0], side * 0.18, height)], r, bend=0.12)
            for y in (0.75, 1.5, 2.05):
                kit.block("dark", Plain(), (LEFT, side * y - 0.02, height - r - 0.012), (x + 0.03 * k + r + 0.01, side * y + 0.02, height + r + 0.012), soft=0.006)
        tank = FURNITURE["tank upper" if side > 0 else "tank lower"]
        cx, cy = (tank[0] + tank[2]) / 2, (tank[1] + tank[3]) / 2
        kit.tube("steel", [(cx, cy, tank[4]), (cx, cy, 2.05), (cx + 1.2, cy, 2.05)], 0.03, bend=0.12, group=HIGH)
        frame = Frame((0, side * WALL_Y, 0), (0, -side, 0))
        for height, out, r, color in ((2.05, 0.10, 0.045, "steel"), (1.92, 0.07, 0.022, "copper"), (1.86, 0.07, 0.016, "orange")):
            ends = [frame.point((side * LEFT, height, out)), frame.point((side * WINDOW, height, out))]
            kit.tube(color, ends, r, group=HIGH)
        for u in np.arange(LEFT + 0.6, WINDOW, 1.5):
            kit.block("dark", frame, (side * u - 0.02, 1.82, 0), (side * u + 0.02, 2.12, 0.15), soft=0.006, group=HIGH)
    for y, r, color in ((0.0, 0.16, "steel"), (0.34, 0.05, "orange"), (-0.3, 0.035, "copper")):
        kit.tube(color, [(LEFT + 0.9, y, TOP - 0.26), (ROOMS[0] - 0.05, y, TOP - 0.26)], r, sides=24, group=HIGH)
    # screens and papers on the walls of the rooms
    upper, lower = Frame((6.5, THICK, 0), (0, 1, 0)), Frame((6.5, -THICK, 0), (0, -1, 0))
    for frame, left, right in ((upper, "ship", "list"), (lower, "core", "power")):
        for middle, name, wide, high in ((-1.05, left, 0.80, 0.445), (1.05, right, 0.40 if right == "list" else 0.72, 0.60 if right == "list" else 0.45)):
            kit.block("black", frame, (middle - wide / 2 - 0.03, 0.70, 0), (middle + wide / 2 + 0.03, 0.70 + high + 0.06, 0.035), soft=0.01)
            kit.sheet("screens", frame, (middle - wide / 2, 0.73), (middle + wide / 2, 0.73 + high), out=0.037, picture=SCREENS[name])
    hall = Frame((ROOMS[0] - THICK, 0, 0), (-1, 0, 0))
    kit.sheet("signs", hall, (-0.19, 0.72), (0.19, 1.235), out=0.004, picture=SIGNS["poster"])
    mess = Frame((ROOMS[1] + THICK, 0, 0), (1, 0, 0))
    kit.sheet("signs", mess, (-0.20, 0.78), (0.09, 1.166), out=0.004, picture=SIGNS["rota"])
    kit.sheet("signs", mess, (0.14, 0.90), (0.34, 1.10), out=0.004, picture=SIGNS["danger"])
    kit.sheet("signs", Frame((LEFT, 0, 0), (1, 0, 0)), (0.85, 0.72), (1.05, 0.92), out=0.004, picture=SIGNS["danger"])
    kit.sheet("signs", Frame((LEFT, 0, 0), (1, 0, 0)), (-1.05, 0.72), (-0.85, 0.92), out=0.004, picture=SIGNS["danger"])


def _stations(kit, plan):
    for wall, side in SIDE.items():
        x = plan["scanners"][wall]
        frame, body = Frame((x, side * WALL_Y, 0), (0, -side, 0)), f"plate {wall}"
        z = PLATE_Z
        kit.block("dark", frame, (-0.19, z - 0.23, 0), (0.19, z + 0.24, 0.014), soft=0.006)
        for a in (-1, 1):
            kit.block("orange", frame, (a * 0.125, z - 0.20, 0.01), (a * 0.175, z + 0.20, 0.052), soft=0.012)
        kit.block("orange", frame, (-0.175, z + 0.155, 0.01), (0.175, z + 0.215, 0.066), soft=0.012)
        kit.block("orange", frame, (-0.175, z - 0.215, 0.01), (0.175, z - 0.155, 0.056), soft=0.012)
        for a in (-0.05, 0.05):
            kit.turned(f"hand lamps {wall}", Frame(frame.point((a, z + 0.185, 0.065)), (0, -side, 0)), [(0.011, 0), (0.011, 0.004), (0.006, 0.008), (0, 0.009)], sides=18)
        kit.block("void", frame, (-0.125, z - 0.155, 0.012), (0.125, z + 0.155, 0.018), soft=0.001)
        kit.sheet("signs", frame, (-0.14, z + 0.255), (0.14, z + 0.325), out=0.004, picture=SIGNS["hand"])
        kit.tube("rubber", [frame.point((-0.10, z - 0.22, 0.03)), frame.point((-0.10, 0.56, 0.03)), frame.point((-0.26, 0.56, 0.03)), frame.point((-0.26, 0.11, 0.03))], 0.014, bend=0.05)
        kit.tube("steel", [frame.point((0.10, z - 0.22, 0.03)), frame.point((0.10, 0.11, 0.03))], 0.012)
        near = Frame((0, 0, 0), (0, -side, 0))
        kit.block("steel", near, (-0.11, -0.14, -0.012), (0.11, 0.14, 0.011), soft=0.006, body=body)
        kit.sheet("screens", near, (-0.10, -0.13), (0.10, 0.13), out=0.0122, picture=SCREENS["hand"], body=body)
        _stand(kit, x, side)
    for name, wall in TASKS.items():
        x, side = plan["stations"][name], SIDE[wall]
        frame, near = Frame((x, side * WALL_Y, 0), (0, -side, 0)), Frame((0, 0, 0), (0, -side, 0))
        _stand(kit, x, side)
        {"card": _card, "buttons": _buttons, "breaker": _breaker, "garbage": _chute}[name](kit, frame, near, side)


def _stand(kit, x, side):
    """A worn frame on the floor that shows where to stand."""
    ground = Plain((x, side * 2.2, 0))
    for a in (-1, 1):
        for b in (-1, 1):
            kit.sheet("stripes", ground, (min(a * 0.34, a * 0.14), min(b * 0.34, b * 0.30)), (max(a * 0.34, a * 0.14), max(b * 0.34, b * 0.30)), out=0.0025)
            kit.sheet("stripes", ground, (min(a * 0.34, a * 0.30), min(b * 0.34, b * 0.14)), (max(a * 0.34, a * 0.30), max(b * 0.34, b * 0.14)), out=0.0030)


def _card(kit, frame, near, side):
    kit.block("dark", frame, (-0.27, 0.80, 0), (0.27, 1.20, 0.014), soft=0.008)
    kit.block("cream", frame, (-0.25, 1.062, 0.01), (0.25, 1.185, 0.064), soft=0.014)
    kit.block("cream", frame, (-0.25, 0.815, 0.01), (0.25, 0.938, 0.064), soft=0.014)
    kit.block("void", frame, (-0.25, 0.936, 0.012), (0.25, 1.064, 0.0145), soft=0.001)
    for h in (0.944, 1.056):
        kit.block("steel", frame, (-0.25, h - 0.006, 0.012), (0.25, h + 0.006, 0.060), soft=0.003)
    kit.block("black", frame, (-0.20, 1.085, 0.06), (0.0, 1.165, 0.068), soft=0.004)
    kit.sheet("screens", frame, (-0.19, 1.092), (-0.01, 1.158), out=0.0685, picture=SCREENS["reader"])
    for k, color in enumerate(("lamp green", "lamp amber", "lamp red")):
        kit.turned(color, Frame(frame.point((0.07 + 0.05 * k, 1.125, 0.063)), (0, -side, 0)), [(0.009, 0), (0.009, 0.003), (0.005, 0.006), (0, 0.007)], sides=16)
    kit.sheet("signs", frame, (-0.14, 0.842), (0.14, 0.912), out=0.0645, picture=SIGNS["card"])
    for a in (-0.235, 0.235):
        for h in (0.83, 0.923, 1.077, 1.17):
            kit.turned("steel", Frame(frame.point((a, h, 0.063)), (0, -side, 0)), [(0.005, 0), (0.005, 0.002), (0, 0.003)], sides=8)
    kit.tube("rubber", [frame.point((0.18, 0.82, 0.03)), frame.point((0.18, 0.58, 0.03)), frame.point((0.30, 0.58, 0.03)), frame.point((0.30, 0.11, 0.03))], 0.012, bend=0.05)
    kit.block("orange", near, (-0.008, -0.05, -0.02), (0.008, 0.05, 0.045), soft=0.005, body="card")
    kit.block("steel", near, (-0.008, -0.045, -0.045), (0.008, 0.045, -0.02), soft=0.003, body="card")
    kit.block("white", near, (-0.060, -0.036, -0.036), (0.052, 0.036, -0.033), soft=0.001, body="card")
    kit.sheet("signs", near, (-0.058, -0.035), (0.050, 0.035), out=-0.0325, picture=SIGNS["badge"], body="card")


def _buttons(kit, frame, near, side):
    kit.block("dark", frame, (-0.27, 0.68, 0), (0.27, 1.315, 0.010), soft=0.006)
    kit.block("cream", frame, (-0.255, 0.695, 0.006), (0.255, 1.30, 0.018), soft=0.008)
    for number, z in enumerate(BUTTONS, 1):
        for low, high in (((-0.073, z - 0.073), (0.073, z - 0.058)), ((-0.073, z + 0.058), (0.073, z + 0.073)), ((-0.073, z - 0.06), (-0.058, z + 0.06)), ((0.058, z - 0.06), (0.073, z + 0.06))):
            kit.block("steel", frame, (*low, 0.014), (*high, 0.030), soft=0.004)
        name = ("one", "two", "three")[number - 1]
        kit.block("black", near, (-0.055, -0.055, -0.012), (0.055, 0.055, 0.011), soft=0.008, body=f"button {number}")
        kit.sheet("screens", near, (-0.047, -0.047), (0.047, 0.047), out=0.0118, picture=SCREENS[name], body=f"button {number}")
        dial = Frame(frame.point((0.165, z, 0.018)), (0, -side, 0))
        kit.turned("steel", dial, [(0.060, 0), (0.060, 0.016), (0.054, 0.020), (0.051, 0.014)], sides=36)
        kit.sheet("signs", dial, (-0.052, -0.052), (0.052, 0.052), out=0.012, picture=SIGNS["gauge"])
        kit.turned(("lamp green", "lamp amber", "lamp red")[number - 1], Frame(frame.point((-0.165, z, 0.018)), (0, -side, 0)), [(0.020, 0), (0.020, 0.005), (0.012, 0.012), (0, 0.014)], sides=24)
        kit.turned("dark", Frame(frame.point((-0.165, z, 0.017)), (0, -side, 0)), [(0.028, 0), (0.028, 0.004), (0.02, 0.004)], sides=24)
    kit.block("dark", frame, (-0.116, 1.316, 0), (0.116, 1.376, 0.015), soft=0.003)
    kit.sheet("signs", frame, (-0.11, 1.319), (0.11, 1.373), out=0.0155, picture=SIGNS["order"])
    for k, a in enumerate((-0.17, 0.0, 0.17)):
        kit.tube(("steel", "copper", "orange")[k], [frame.point((a, 0.69, 0.035)), frame.point((a, 0.11, 0.035))], 0.018)
        kit.turned("dark", Frame(frame.point((a, 0.60, 0.035)), (0, -side, 0)), [(0.026, -0.027), (0.026, 0.027)], axis=1, sides=20)


def _lever(kit, near, body, color):
    kit.block("steel", near, (-0.046, -0.008, 0.0), (0.046, 0.008, 0.185), soft=0.004, body=body)
    kit.tube(color, [near.point((-0.056, 0, 0.200)), near.point((0.056, 0, 0.200))], 0.018, sides=20, body=body)
    for a in (-0.058, 0.058):
        kit.turned("steel", Frame(near.point((a, 0, 0.200)), near.turn[:, 2]), [(0.021, -0.004), (0.021, 0.004), (0, 0.004)], axis=0, sides=20, body=body)
    kit.tube("dark", [near.point((-0.062, 0, 0)), near.point((0.062, 0, 0))], 0.016, body=body)


def _breaker(kit, frame, near, side):
    kit.block("dark", frame, (-0.24, 0.70, 0), (0.24, 1.33, 0.012), soft=0.006)
    for a in (-1, 1):
        kit.block("blue", frame, (a * 0.066, 0.76, 0.008), (a * 0.225, 1.26, 0.050), soft=0.014)
    kit.block("blue", frame, (-0.225, 1.15, 0.008), (0.225, 1.30, 0.050), soft=0.014)
    kit.block("void", frame, (-0.066, 0.76, 0.01), (0.066, 1.15, 0.0125), soft=0.001)
    kit.sheet("signs", frame, (-0.16, 1.185), (0.16, 1.265), out=0.0505, picture=SIGNS["breaker"])
    kit.sheet("signs", frame, (0.095, 1.065), (0.195, 1.1275), out=0.0505, picture=SIGNS["off"])
    kit.sheet("signs", frame, (0.095, 0.80), (0.195, 0.8625), out=0.0505, picture=SIGNS["on"])
    kit.sheet("signs", frame, (-0.205, 0.93), (-0.085, 1.05), out=0.0505, picture=SIGNS["volt"])
    kit.turned("lamp red", Frame(frame.point((-0.145, 0.85, 0.05)), (0, -side, 0)), [(0.016, 0), (0.016, 0.005), (0.009, 0.011), (0, 0.012)], sides=20)
    _lever(kit, near, "breaker", "orange")
    for k in range(4):
        a = -0.15 + 0.1 * k
        kit.tube(("rubber", "orange", "rubber", "copper")[k], [frame.point((a, 0.71, 0.03)), frame.point((a, 0.11, 0.03))], 0.020)
        kit.tube(("rubber", "orange", "rubber", "copper")[k], [frame.point((a, 1.32, 0.03)), frame.point((a, TOP - 0.02, 0.03))], 0.020, group=HIGH)


def _chute(kit, frame, near, side):
    kit.block("dark", frame, (-0.17, 0.78, 0), (0.17, 1.24, 0.012), soft=0.006)
    for a in (-1, 1):
        kit.block("cream", frame, (a * 0.066, 0.80, 0.008), (a * 0.155, 1.22, 0.046), soft=0.012)
    kit.block("void", frame, (-0.066, 0.80, 0.01), (0.066, 1.22, 0.0125), soft=0.001)
    kit.sheet("signs", frame, (-0.15, 1.258), (0.15, 1.333), out=0.004, picture=SIGNS["chute"])
    _lever(kit, near, "garbage", "rubber")
    kit.block("stripes", frame, (-0.30, 0.14, 0), (0.30, 0.74, 0.016), soft=0.008)
    kit.block("steel", frame, (-0.245, 0.195, 0.01), (0.245, 0.685, 0.044), soft=0.02)
    kit.block("dark", frame, (-0.20, 0.24, 0.04), (0.20, 0.64, 0.047), soft=0.006)
    kit.block("steel", frame, (-0.185, 0.255, 0.042), (0.185, 0.625, 0.052), soft=0.008)
    kit.tube("dark", [frame.point((-0.10, 0.56, 0.05)), frame.point((-0.10, 0.56, 0.085)), frame.point((0.10, 0.56, 0.085)), frame.point((0.10, 0.56, 0.05))], 0.010, bend=0.025)
    for h in (0.30, 0.58):
        kit.tube("dark", [frame.point((-0.235, h - 0.05, 0.05)), frame.point((-0.235, h + 0.05, 0.05))], 0.014)
    kit.sheet("signs", frame, (-0.06, 0.32), (0.06, 0.44), out=0.0525, picture=SIGNS["danger"])


def _lights(spec):
    """One lamp for each fixture on the ceiling, and the glow of the reactor."""
    import mujoco

    spot, point = mujoco.mjtLightType.mjLIGHT_SPOT, mujoco.mjtLightType.mjLIGHT_POINT
    for x, y in LAMPS:
        warm = y < 0 and ROOMS[0] < x < ROOMS[1]
        spec.worldbody.add_light(name=f"lamp {x} {y}", type=spot, pos=[x, y, TOP - 0.15], dir=[0, 0, -1], cutoff=80, exponent=1, diffuse=(1.0, 0.80, 0.56) if warm else (1.0, 0.96, 0.89), specular=[1, 1, 1], ambient=[0, 0, 0],
                                 intensity=520000, bulbradius=0.15, range=9, castshadow=True, attenuation=[1, 0, 0.25])
        # the light that comes back from the floor and the walls
        spec.worldbody.add_light(name=f"bounce {x} {y}", type=point, pos=[x, y * 0.9, 1.2], diffuse=(1.0, 0.82, 0.62) if warm else (0.92, 0.96, 1.0), specular=[0, 0, 0], ambient=[0, 0, 0],
                                 intensity=60000, bulbradius=0.3, range=6, castshadow=False, attenuation=[1, 0, 0.5])
    for x, y in BEACONS:  # dark until the alarm, see env/picture.py
        spec.worldbody.add_light(name=f"beacon {x} {y}", type=point, pos=[x, y, 2.2], diffuse=[0, 0, 0], specular=[0, 0, 0], ambient=[0, 0, 0], intensity=800000 if x < ROOMS[0] else 330000, bulbradius=0.1, range=9, castshadow=False, attenuation=[1, 0, 0.3])
    spec.worldbody.add_light(name="core", type=point, pos=[CORE[0] + 0.55, 0, 0.8], diffuse=GLOW["cyan"], specular=[1, 1, 1], ambient=[0, 0, 0], intensity=90000, bulbradius=0.1, range=5, castshadow=False, attenuation=[1, 0, 0.6])
    numbers = {"fallback.environment_light_intensity": 9000, "bloom.enabled": 1, "bloom.strength": 0.12, "bloom.levels": 6, "ao.enabled": 1, "ao.type": 2, "ao.quality": 2, "ao.radius": 0.35, "ao.power": 1.2, "ao.low_pass_filter": 2, "ao.upsampling": 2, "aa.fxaa": 1, "shadows.type": 2, "shadows.map_size": 2048,
               "cg.tone_mapping": 2, "cg.exposure": 0.25, "haze.enabled": 0, "skybox.enabled": 0}
    for name, value in numbers.items():
        spec.add_numeric(name=f"filament.{name}", data=[value], size=1)

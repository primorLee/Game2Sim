"""The shapes of the raft and of everything on it: a castaway's raft of old boat planks, a copper still, a fire bowl, and a few tools.

Every design is our own. Places and sizes come from the contact shapes in env/scene.py, so both stay together.
"""

import math

import numpy as np

from env.look import Frame, spun
from env.scene import BASIN_Z, CUP_H, CUP_R, GRILL_Z, NAIL, NAIL_Y, PLATE, SEA, STAND_X, STAND_Z, TILE, TILES, corner

PAINT = {"purifier": "teal planks", "grill": "coral planks", "bench": "white planks", "spare": "planks"}  # what each foundation was made from


def contact(kit, name):
    """Middle and half size of a contact shape, as its body sees it."""
    geom = next(g for g in kit.spec.geoms if g.name == name)
    return np.array(geom.pos), np.array(geom.size)


def raft(kit, plan):
    """Four foundations. Each one is a deck of uneven planks on beams and logs, and sinks on its own."""
    half, dice = TILE / 2 - 0.005, kit.dice
    for number, name in enumerate(TILES):
        kit.body = f"tile {name}"
        sx, sy = corner(plan, name)
        out = (sx, sy * plan["mirror"])  # the two sides at the sea, as this body sees them
        along = number in (1, 2)  # the planks of neighbors run across each other
        turn = spun(math.pi / 2) if along else np.eye(3)
        frame = Frame(turn=turn)
        ends = [(way, out @ turn[:2, 0] * way > 0) for way in (1, -1)]
        wide = dice.uniform(0.8, 1.25, 11)
        edges = np.concatenate([[0], np.cumsum(wide)]) / wide.sum() * 2 * half - half
        for k, (low, high) in enumerate(zip(edges, edges[1:])):
            top, gap = -dice.uniform(0.0, 0.0035), dice.uniform(0.0025, 0.005)
            reach = {way: half - dice.uniform(0, 0.012) if at_sea else half for way, at_sea in ends}
            material = PAINT[name] if dice.random() < 0.62 else "planks" if dice.random() < 0.85 else "white planks"
            kit.block(material, frame, (-reach[-1], low + gap, top - 0.027), (reach[1], high - gap, top), soft=0.0045)
            for x in (-half + 0.055, 0.0, half - 0.055):
                for y in (low + 0.3 * (high - low), low + 0.7 * (high - low)):
                    kit.turned("iron", Frame(frame.point((x + dice.uniform(-0.006, 0.006), y + dice.uniform(-0.006, 0.006), top))), [(0.0052, -0.001), (0.0048, 0.0006), (0, 0.0009)], sides=8)
        for x in (-half + 0.055, 0.0, half - 0.055):  # the beams below
            kit.block("fresh wood", frame, (x - 0.045, -half + 0.004, -0.098), (x + 0.045, half - 0.004, -0.032), soft=0.006)
        for k, y in enumerate(np.linspace(-half + 0.10, half - 0.10, 5)):  # logs, and between them canisters that keep the raft up
            if k % 2 == 0:
                bent = [(x, y + dice.uniform(-0.012, 0.012), -0.168 + dice.uniform(-0.006, 0.006)) for x in np.linspace(-half + 0.02, half - 0.02 + 0.05 * dice.random(), 5)]
                kit.tube("bark", frame.point(bent), (0.078, 0.068), sides=14)
            else:
                for x in (-0.38, 0.38):
                    kit.block("yellow plastic" if (k + number) % 2 else "barrel", frame, (x - 0.20, y - 0.115, -0.235), (x + 0.20, y + 0.115, -0.10), soft=0.03)
        for side, axis in ((out[0], 0), (out[1], 1)):  # a board along each side at the sea, held by rope
            rim = Frame(turn=spun({(0, 1): 0, (0, -1): math.pi, (1, 1): math.pi / 2, (1, -1): -math.pi / 2}[axis, int(side)]))
            low, high = -half + dice.uniform(0, 0.02), half - dice.uniform(0, 0.02)
            kit.block(PAINT[name] if dice.random() < 0.5 else "planks", rim, (half + 0.001, low, -0.125), (half + 0.023, high, -0.012), soft=0.005)
            for y in (-0.56, 0.02, 0.58):
                for k in range(4):
                    z = y + 0.0125 * k + dice.uniform(-0.001, 0.001)
                    kit.tube("rope", [rim.point(p) for p in ((half - 0.03, z, -0.006), (half + 0.029, z + 0.002, -0.006), (half + 0.029, z + 0.004, -0.131), (half - 0.05, z + 0.006, -0.131))], 0.0062, sides=8, bend=0.012)
    kit.body = "tile spare"  # flat things that the robot can drive over
    kit.block("straw", Frame((0.06, -0.05, 0), spun(0.22)), (-0.34, -0.22, 0.0), (0.34, 0.22, 0.004), soft=0.0015)
    spiral = [(-0.40 + (0.045 + 0.0021 * a) * math.cos(a), 0.36 * -np.sign(out[1]) + (0.045 + 0.0021 * a) * math.sin(a), 0.006) for a in np.arange(0, 11.5 * math.pi, 0.35)]
    kit.tube("rope", spiral, 0.0062, sides=7, bend=0.004)
    for at, heading, long in (((0.36, 0.30), 2.5, 0.62), ((0.30, 0.40), 2.95, 0.55)):
        palm(kit, Frame((*at, 0.004), spun(heading)), long, 0.006)


def palm(kit, frame, long, high=0.03):
    """A palm leaf that lies flat: a stem with many narrow leaves."""
    kit.tube("leaf", frame.point([(0, 0, 0.003), (0.5 * long, 0.01, 0.004), (long, 0.0, 0.002)]), (0.006, 0.002), sides=6)
    for k in range(17):
        x = (0.14 + 0.86 * k / 17) * long
        for side in (1, -1):
            reach = 0.30 * long * math.sin(math.pi * (0.16 + 0.78 * k / 17)) * kit.dice.uniform(0.85, 1.1)
            s = np.linspace(0, 1, 5)
            lean = 0.9 - 0.3 * k / 17
            middle = np.column_stack([x + reach * s * math.cos(lean), side * reach * s * math.sin(lean), 0.002 + high * np.sin(math.pi * s * 0.9) * kit.dice.uniform(0.3, 1)])
            across = 0.011 * np.sin(math.pi * np.clip(0.12 + 0.88 * s, 0, 1))[:, None] * np.array([math.sin(lean), -side * math.cos(lean), 0])
            points = np.stack([middle - across, middle + across], 1)
            kit.net("leaf", frame.point(points), np.stack([np.column_stack([s, np.full(5, v)]) for v in (0.1 + 0.05 * k, 0.2 + 0.05 * k)], 1), both=True)


def still(kit):
    """The purifier: a small iron stove with a copper boiler. What is poured into the pan drips out of the pipe, clean."""
    kit.body = "purifier"
    _, size = contact(kit, "purifier body")
    w, at = size[0], Frame()
    for x in (-1, 1):
        for y in (-1, 1):
            kit.turned("iron", Frame((x * (w - 0.035), y * (w - 0.035), 0)), [(0.022, 0), (0.016, 0.01), (0.014, 0.05)], sides=12)
    kit.turned("sooty", at, [(0, 0.045), (w - 0.012, 0.045), (w, 0.052), (w, 0.30), (w - 0.006, 0.306), (0, 0.306)], sides=64, corner=9)
    for z in (0.066, 0.288):
        kit.turned("iron", at, [(w, z - 0.011), (w + 0.005, z - 0.009), (w + 0.005, z + 0.009), (w, z + 0.011)], sides=64, corner=9)
    door = Frame((-w, 0, 0.165))
    kit.block("iron", door, (-0.012, -0.095, -0.075), (0.002, 0.095, 0.075), soft=0.005)
    kit.block("coals", door, (-0.0135, -0.066, -0.045), (-0.010, 0.066, 0.045), soft=0.001)
    for y in np.linspace(-0.066, 0.066, 7):
        kit.block("iron", door, (-0.021, y - 0.0045, -0.050), (-0.012, y + 0.0045, 0.050), soft=0.002)
    for z in (-0.045, 0.045):  # the hinges
        kit.tube("iron", [door.point((-0.008, -0.101, z - 0.016)), door.point((-0.008, -0.101, z + 0.016))], 0.0065, sides=10)
    kit.tube("iron", [door.point(p) for p in ((-0.012, 0.082, -0.022), (-0.034, 0.082, -0.022), (-0.034, 0.082, 0.022), (-0.012, 0.082, 0.022))], 0.0042, sides=8, bend=0.01)
    b = w - 0.010  # the boiler
    kit.turned("copper", at, [(b - 0.02, 0.306), (b, 0.318), (b, 0.515), (b - 0.006, 0.530), (b - 0.006, 0.542)], sides=64, corner=7)
    for z in (0.335, 0.505):
        kit.turned("iron", at, [(b, z - 0.010), (b + 0.004, z - 0.008), (b + 0.004, z + 0.008), (b, z + 0.010)], sides=64, corner=7)
        for k in range(36):
            a = 2 * math.pi * (k + 0.5) / 36
            far = (b + 0.004) * (abs(math.cos(a)) ** 7 + abs(math.sin(a)) ** 7) ** (-1 / 7)
            n = np.array([math.copysign(abs(math.cos(a)) ** 6, math.cos(a)), math.copysign(abs(math.sin(a)) ** 6, math.sin(a)), 0])
            n /= np.linalg.norm(n)
            kit.turned("copper", Frame((far * math.cos(a), far * math.sin(a), z), np.column_stack([np.cross([0, 0, 1], n), [0, 0, 1], n])), [(0.0050, 0), (0.0042, 0.0022), (0, 0.0032)], sides=8)
    low = BASIN_Z - 0.08  # the pan on top
    kit.turned("copper", at, [(0, low + 0.004), (0.138, low + 0.004), (0.1395, low + 0.008), (0.1405, BASIN_Z - 0.006), (0.143, BASIN_Z), (0.156, BASIN_Z + 0.001), (0.160, BASIN_Z - 0.004), (0.158, BASIN_Z - 0.010), (0.153, BASIN_Z - 0.012), (0.150, low), (0, low)], sides=64, corner=11)
    for side in (1, -1):
        kit.tube("iron", [(x, side * y, z) for x, y, z in ((-0.045, 0.150, BASIN_Z - 0.030), (-0.045, 0.184, BASIN_Z - 0.026), (0.045, 0.184, BASIN_Z - 0.026), (0.045, 0.150, BASIN_Z - 0.030))], 0.0045, sides=8, bend=0.018)
    pipe, _ = contact(kit, "spout")
    z = pipe[2]
    kit.turned("copper", Frame((-b, 0, z), np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)), [(0.026, -0.002), (0.026, 0.005), (0.016, 0.012), (0.011, 0.016)], sides=24)
    kit.tube("copper", [(-b, 0, z), (STAND_X, 0, z), (STAND_X, 0, z - 0.045)], 0.0095, sides=16, bend=0.045)
    kit.turned("copper", Frame((STAND_X, 0, z - 0.048)), [(0.0075, 0), (0.0125, 0.001), (0.0125, 0.010), (0.0095, 0.012)], sides=16)
    place, flat = contact(kit, "cup stand")  # the shelf for the cup
    kit.block("fresh wood", Frame(place), -flat, flat, soft=0.004)
    for y in (-0.05, 0.05):
        kit.tube("iron", [(-w - 0.004, y, 0.20), (-w - 0.012, y, 0.262), (STAND_X - 0.045, y, place[2] - flat[2] - 0.005)], 0.0052, sides=8, bend=0.02)


def grill(kit):
    """A steel bowl full of coals on four legs, and a grid over it."""
    kit.body, at = "grill", Frame()
    kit.like("rust", "grill leg", soft=0.003, grow=-0.004)
    bowl, size = contact(kit, "fire bowl")
    low, high, w = bowl[2] - size[2], bowl[2] + size[2], size[0]
    kit.turned("sooty", at, [(0, low), (0.55 * w, low), (0.88 * w, low + 0.025), (w, low + 0.07), (w + 0.004, high), (w + 0.010, high + 0.004), (w + 0.008, high + 0.009), (w - 0.004, high + 0.006), (w - 0.008, low + 0.07), (0, low + 0.05)], sides=64, corner=5)
    s = np.linspace(-1, 1, 25)
    x, y = np.meshgrid(s, s)
    lumps = kit.dice.uniform(-0.007, 0.007, x.shape)
    kit.net("coals", np.stack([x * (w - 0.012), y * (w - 0.012), high - 0.012 - 0.018 * (x**2 + y**2) / 2 + lumps], -1), np.stack([x * 0.5 + 0.5, y * 0.5 + 0.5], -1))
    edge, r = 0.196, 0.0042
    for side in (1, -1):
        kit.tube("iron", [(side * edge, -edge, GRILL_Z - 0.008), (side * edge, edge, GRILL_Z - 0.008)], 0.0065, sides=10)
        kit.tube("iron", [(-edge, side * edge, GRILL_Z - 0.008), (edge, side * edge, GRILL_Z - 0.008)], 0.0065, sides=10)
    for y in np.linspace(-edge, edge, 19)[1:-1]:
        kit.tube("iron", [(-edge, y, GRILL_Z - r), (edge, y, GRILL_Z - r)], r, sides=8)
    for x in (-0.07, 0.07):
        kit.tube("iron", [(x, -edge, GRILL_Z - 3 * r), (x, edge, GRILL_Z - 3 * r)], r, sides=8)
    for side in (1, -1):
        kit.tube("iron", [(side * edge, -0.04, GRILL_Z - 0.010), (side * (edge + 0.032), -0.04, GRILL_Z - 0.010), (side * (edge + 0.032), 0.04, GRILL_Z - 0.010), (side * edge, 0.04, GRILL_Z - 0.010)], 0.0048, sides=8, bend=0.014)


def boards(kit, name, number, materials, along=1):
    """The top of a table, from a few boards."""
    at, size = contact(kit, name)
    edges = np.linspace(-size[1 - along], size[1 - along], number + 1)
    for k, (low, high) in enumerate(zip(edges, edges[1:])):
        a, b = -size.copy(), size.copy()
        a[1 - along], b[1 - along] = low + 0.0015, high - 0.0015
        a[along] += kit.dice.uniform(0, 0.006)
        b[along] -= kit.dice.uniform(0, 0.006)
        b[2] -= kit.dice.uniform(0, 0.0008)
        kit.block(materials[k % len(materials)], Frame(at), a, b, soft=0.004)


def table(kit, plan):
    kit.body = "table"
    boards(kit, "table top", 3, ("planks", "teal planks", "planks"))
    kit.like("fresh wood", "table leg", soft=0.004)
    _, size = contact(kit, "table top")
    for side in (1, -1):
        kit.block("fresh wood", Frame(), (side * (size[0] - 0.030), -size[1] + 0.05, 0.355), (side * (size[0] - 0.012), size[1] - 0.05, 0.418))
    at, size = contact(kit, "canteen")
    low = at[2] - size[1]
    bottle = Frame((at[0], at[1], low))
    kit.turned("canvas", bottle, [(0, 0), (0.050, 0.0), (0.0545, 0.006), (0.0550, 0.060), (0.0545, 0.112), (0.046, 0.128), (0.030, 0.136)], sides=32, soft=60)
    kit.turned("steel", bottle, [(0.032, 0.132), (0.026, 0.139), (0.024, 0.142), (0.024, 0.160), (0.020, 0.160)], sides=24)
    for z in (0.030, 0.095):
        kit.turned("iron", bottle, [(0.0552, z - 0.006), (0.0572, z - 0.005), (0.0572, z + 0.005), (0.0552, z + 0.006)], sides=32)
    funnel, size = contact(kit, "funnel")
    top, r = funnel[2] + size[1], size[0]
    kit.turned("enamel", Frame((funnel[0], funnel[1], top)), [(0.012, -0.060), (0.014, -0.046), (r - 0.003, -0.004), (r, 0.0), (r - 0.002, 0.0015), (r - 0.006, -0.003), (0.011, -0.046), (0.009, -0.060)], sides=36)
    kit.turned("iron", Frame((funnel[0], funnel[1], top)), [(r - 0.001, -0.002), (r + 0.0016, -0.0005), (r - 0.001, 0.0022), (r - 0.003, 0.0005)], sides=36)
    dish, _ = contact(kit, "dish")
    z = dish[2] - 0.004
    kit.turned("enamel", Frame((dish[0], dish[1], z)), [(0, 0.0), (0.050, 0.0), (0.073, 0.012), (0.0775, 0.0145), (0.0775, 0.0162), (0.073, 0.0155), (0.052, 0.0055), (0.045, 0.008), (0, 0.008)], sides=40, soft=50)
    kit.turned("red enamel", Frame((dish[0], dish[1], z)), [(0.0772, 0.0138), (0.0790, 0.0152), (0.0772, 0.0168), (0.0755, 0.0160)], sides=40)
    tray, _ = contact(kit, "tray")
    kit.turned("straw", Frame((tray[0], tray[1], z)), [(0, 0.0), (0.070, 0.0), (0.077, 0.004), (0.078, 0.014), (0.074, 0.0165), (0.070, 0.013), (0.066, 0.008), (0, 0.008)], sides=36, soft=50)
    kit.body = "hook rest"
    kit.like("fresh wood", "hook rest", soft=0.003)


def bench(kit):
    kit.body = "bench"
    boards(kit, "bench top", 3, ("white planks", "planks", "planks"))
    kit.like("fresh wood", "bench leg")
    _, size = contact(kit, "bench top")
    for side in (1, -1):
        kit.block("fresh wood", Frame(), (side * (size[0] - 0.030), -size[1] + 0.05, 0.255), (side * (size[0] - 0.012), size[1] - 0.05, 0.318))
    for k in range(4):  # a shelf near the ground with a tool box, and a saw that leans on it
        y = -0.17 + 0.115 * k
        kit.block("planks", Frame(), (-0.165, y - 0.052, 0.085), (0.165, y + 0.052, 0.100))
    box = Frame((0.02, -0.08, 0.100), spun(0.12))
    kit.block("red enamel", box, (-0.085, -0.15, 0), (0.085, 0.15, 0.095), soft=0.006)
    kit.block("red enamel", box, (-0.088, -0.153, 0.097), (0.088, 0.153, 0.118), soft=0.008)
    kit.tube("steel", [box.point(p) for p in ((0, -0.06, 0.116), (0, -0.06, 0.142), (0, 0.06, 0.142), (0, 0.06, 0.116))], 0.006, sides=10, bend=0.012)
    for y in (-0.09, 0.09):
        kit.block("steel", box, (-0.0925, y - 0.014, 0.075), (-0.085, y + 0.014, 0.112), soft=0.002)
    can = Frame((-0.06, 0.165, 0.100))
    kit.turned("rust", can, [(0, 0), (0.038, 0), (0.038, 0.088), (0.036, 0.090), (0.034, 0.086), (0.034, 0.05), (0, 0.05)], sides=28)
    for k in range(14):  # spare nails
        a, r = kit.dice.uniform(0, 6.28), kit.dice.uniform(0, 0.026)
        x, y = -0.06 + r * math.cos(a), 0.165 + r * math.sin(a)
        kit.tube("steel", [(x * 0.9 - 0.006, y, 0.15), (x + 0.02 * (x + 0.06) / 0.03, y + 0.02 * (y - 0.165) / 0.03, 0.198 + kit.dice.uniform(0, 0.012))], 0.002, sides=6)
    kit.body = "hammer rest"
    kit.like("fresh wood", "hammer rest", soft=0.003)
    kit.like("planks", "hammer shelf", soft=0.004)


def tools(kit):
    """What the robot takes into its hand. Each handle has the width of its contact shape."""
    at = Frame()
    kit.body = "cup"  # a mug of red enamel with a handle of wood
    r = CUP_R + 0.002
    kit.turned("red enamel", at, [(0, 0), (r - 0.006, 0), (r - 0.001, 0.004), (r, 0.010), (r, CUP_H - 0.003)], sides=40, soft=50)
    kit.turned("enamel", at, [(r - 0.0032, CUP_H - 0.002), (r - 0.0035, 0.012), (r - 0.007, 0.007), (0, 0.006)], sides=40, soft=50)
    kit.turned("black", at, [(r - 0.001, CUP_H - 0.004), (r + 0.0012, CUP_H - 0.0022), (r + 0.0006, CUP_H), (r - 0.003, CUP_H), (r - 0.0042, CUP_H - 0.002), (r - 0.003, CUP_H - 0.004)], sides=40, soft=70)
    grip, size = contact(kit, "cup handle")
    kit.block("fresh wood", Frame(grip), (-size[0], -size[1], -size[2]), (0.012, size[1], size[2]), soft=0.0055)
    for z in (-0.022, 0.008):  # two straps hold it to the mug
        kit.block("steel", Frame(grip), (0.008, -size[1] - 0.0008, z - 0.005), (0.036, size[1] + 0.0008, z + 0.005), soft=0.002)

    for n in (1, 2):
        kit.body = f"plate {n}"
        x, y, z = PLATE
        kit.block("steel", at, (-x, -y, -z), (x, y, z), soft=0.0012)
        bar, size = contact(kit, f"plate {n} handle")
        kit.block("iron", Frame(bar), -size, size, soft=0.003)
        kit.turned("iron", Frame((0, 0, z)), [(0.030, -0.001), (0.028, 0.003), (0.020, 0.006), (0.0, 0.007)], sides=20)  # the weld
        for px in (-x + 0.014, x - 0.014):
            for py in np.linspace(-y + 0.016, y - 0.016, 7):
                kit.turned("iron", Frame((px, py, z)), [(0.0062, 0), (0.0052, 0.0024), (0, 0.0036)], sides=10)
        for way, mark in ((1, "a"), (-1, "b")):
            kit.body = f"plate {n}"
            kit.turned("black", Frame((0, way * NAIL_Y, z)), [(0.0090, 0.0002), (0, 0.0004)], sides=16)
            kit.body = f"nail {n} {mark}"
            kit.turned("steel", at, [(0, -0.030), (0.0015, -0.028), (0.0038, -0.014), (0.0038, NAIL + 0.003)], sides=12)
            kit.turned("steel", at, [(0.004, NAIL + 0.0025), (0.0115, NAIL + 0.0035), (0.0120, NAIL + 0.0060), (0.0110, NAIL + 0.0085), (0, NAIL + 0.0092)], sides=20)

    kit.body = "hammer"
    bar, size = contact(kit, "hammer handle")
    start, end, w = bar[0] - size[0], bar[0] + size[0], size[1]
    lying = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)  # z of a turned part along x of the body
    kit.turned("fresh wood", Frame((0, 0, 0), lying), [(0, start), (0.8 * w, start), (w, start + 0.005), (w, start + 0.13), (0.86 * w, start + 0.17), (0.80 * w, end + 0.040), (0, end + 0.042)], sides=40, corner=4.5)
    kit.turned("canvas", Frame((0, 0, 0), lying), [(w, start + 0.018), (w + 0.0008, start + 0.020), (w + 0.0008, start + 0.108), (w, start + 0.110)], sides=40, corner=4.5)
    head, size = contact(kit, "hammer head")
    top = Frame(head)
    h = size[2]
    kit.turned("iron", top, [(0, -h), (0.0200, -h), (0.0218, -h + 0.002), (0.0218, -h + 0.016), (0.0165, -h + 0.024), (0.0165, -h + 0.030), (0.0200, -h + 0.036), (0.0200, 0.018), (0, 0.018)], sides=36, corner=3.2)
    wedge = np.linspace(0, 1, 7)
    for side in (1, -1):  # the thin end
        kit.net("iron", np.stack([np.column_stack([head[0] + side * (0.020 - 0.0165 * wedge**0.8), np.full(7, y * side), head[2] + 0.018 + (h - 0.018) * wedge]) for y in (-0.019, 0.019)], 1), np.stack([np.column_stack([wedge * 0.1, np.full(7, v)]) for v in (0, 0.1)], 1), both=True)
        kit.net("iron", np.stack([np.column_stack([head[0] - s * side * (0.020 - 0.0165 * wedge**0.8), np.full(7, side * 0.019), head[2] + 0.018 + (h - 0.018) * wedge]) for s in (-1, 1)], 1), np.stack([np.column_stack([wedge * 0.1, np.full(7, v)]) for v in (0, 0.1)], 1), both=True)

    kit.body = "hook"  # a long pole with an iron rake
    bar, size = contact(kit, "hook pole")
    w, start, end = size[1], bar[0] - size[0], bar[0] + size[0]
    kit.turned("fresh wood", Frame((0, 0, 0), lying), [(0, start), (w, start), (w, start + 0.36), (0.97 * w, start + 0.68), (0.90 * w, end - 0.01), (0, end)], sides=32, corner=3.6)
    butt, size = contact(kit, "hook butt")
    low, high = butt[0] - size[0], butt[0] + size[0]
    kit.turned("iron", Frame((0, 0, 0), lying), [(0, low), (size[1] - 0.003, low), (size[1], low + 0.003), (size[1], high - 0.001), (size[1] - 0.002, high + 0.001)], sides=32, corner=4.5)
    for x in (0.16, 0.17, 0.18, 0.19, end - 0.075, end - 0.065, end - 0.055):
        kit.turned("blue rope" if x < 0.5 else "rope", Frame((0, 0, 0), lying), [(w - 0.002, x - 0.005), (w + 0.0015, x - 0.003), (w + 0.0015, x + 0.003), (w - 0.002, x + 0.005)], sides=24, corner=3.6)
    rake, size = contact(kit, "hook prong")
    x, reach, deep = rake[0], size[1], 2 * size[2]
    kit.turned("iron", Frame((0, 0, 0), lying), [(w, x - 0.045), (w + 0.004, x - 0.043), (w + 0.004, x + 0.006), (w, x + 0.010), (0, x + 0.010)], sides=28, corner=3.5)
    lips = [g for g in kit.spec.geoms if g.name.startswith("hook lip")]
    wide = max((abs(g.pos[1]) + 0.7 * g.size[1] for g in lips), default=reach)
    back = min((g.pos[0] - 0.7 * g.size[1] for g in lips), default=x)
    for z in (-0.016, -0.6 * deep):  # two cross bars that bend back at both ends, like open arms
        kit.tube("iron", [(back, -wide, z), (x, -reach, z), (x, reach, z), (back, wide, z)], 0.0068, sides=10, bend=0.04)
    for px, y in [(x, y) for y in np.linspace(-0.9 * reach, 0.9 * reach, 4)] + [(back, -wide), (back, wide)]:
        kit.tube("iron", [(px, y, -0.012), (px + 0.001, y, -0.6 * deep), (px - 0.006, y, -deep)], (0.0070, 0.0024), sides=9, bend=0.04)

    kit.body = "barrel"
    _, size = contact(kit, "barrel")
    r, h = size[0], size[1]
    side = [(r - 0.012, -h), (r - 0.002, -h + 0.010), (r, -h + 0.022), (r, -0.26 * h * 2), (r - 0.006, -0.25 * h * 2), (r - 0.006, -0.235 * h * 2), (r, -0.225 * h * 2), (r, 0.225 * h * 2), (r - 0.006, 0.235 * h * 2), (r - 0.006, 0.25 * h * 2), (r, 0.26 * h * 2), (r, h - 0.022), (r - 0.002, h - 0.008), (r - 0.010, h), (r - 0.018, h - 0.002), (r - 0.022, h - 0.014)]
    kit.turned("barrel", at, [(0, -h), *side], sides=48, soft=50, picture=True)
    kit.turned("yellow plastic", Frame((0, 0, h - 0.014)), [(r - 0.022, 0), (0, 0.001)], sides=48)
    for x, size in ((0.08, 0.026), (-0.08, 0.018)):
        kit.turned("black", Frame((x, 0, h - 0.014)), [(size, 0), (size, 0.010), (size - 0.003, 0.012), (0, 0.012)], sides=20)
    net = [(1.02 * r * math.cos(a), 1.02 * r * math.sin(a), 0.055 * math.sin(5 * a)) for a in np.linspace(0, 2 * math.pi, 61)]
    kit.tube("rope", net, 0.005, sides=7, bend=0.004)
    kit.tube("rope", [(x, y, -z) for x, y, z in net], 0.005, sides=7, bend=0.004)

    kit.body = "potato"
    size = np.array(contact(kit, "potato")[1])
    a, b = np.meshgrid(np.linspace(0, 2 * math.pi, 41), np.linspace(-math.pi / 2, math.pi / 2, 21))
    d = np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], -1)
    lumps = 1 + 0.035 * np.sin(3.1 * d[..., 0] + 2 * d[..., 1]) * np.cos(2.7 * d[..., 2] + 1) + 0.02 * np.sin(6 * d[..., 1] + 4 * d[..., 0])
    points = d * size * lumps[..., None]
    kit.net("potato", points, np.stack([a / (2 * math.pi) * 2, b / math.pi + 0.5], -1))  # env/picture.py shows this one or the cooked one
    kit.net("cooked potato", points, points[..., :2] / 0.13 + 0.5)  # the marks of the grid run straight across


DEBRIS = ("plank", "leaf", "bottle", "crate", "plank two", "leaf two")


def drifting(kit):
    """What the current brings. env/picture.py moves these things, and no trial knows of them."""
    import mujoco

    for k, name in enumerate(DEBRIS):
        body = kit.spec.worldbody.add_body(name=f"drift {name}", pos=[5 + k, 0, SEA])
        assert isinstance(body, mujoco.MjsBody)
        kit.body, at = body.name, Frame()
        if "plank" in name:
            kit.block("white planks" if name == "plank" else "planks", at, (-0.45, -0.07, -0.014), (0.45, 0.07, 0.014), soft=0.005)
            for x in (-0.38, 0.38):
                kit.turned("iron", Frame((x, 0.02, 0.014)), [(0.006, 0), (0.005, 0.001), (0, 0.0015)], sides=8)
        elif "leaf" in name:
            palm(kit, Frame((-0.45, 0, 0.0)), 0.95, 0.035)
        elif name == "bottle":
            flat = Frame((0, 0, 0.012), np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float))
            kit.turned("bottle", flat, [(0, -0.12), (0.030, -0.12), (0.035, -0.11), (0.035, -0.03), (0.032, -0.02), (0.035, -0.01), (0.035, 0.05), (0.014, 0.10), (0.013, 0.12)], sides=24)
            kit.turned("red enamel", flat, [(0.015, 0.115), (0.015, 0.135), (0, 0.136)], sides=16)
        else:
            for z in (-0.10, 0.0, 0.10):
                for side in (1, -1):
                    kit.block("fresh wood", at, (-0.20, side * 0.14 - 0.008, z - 0.04), (0.20, side * 0.14 + 0.008, z + 0.04))
                    kit.block("fresh wood", at, (side * 0.20 - 0.008, -0.13, z - 0.04), (side * 0.20 + 0.008, 0.13, z + 0.04))
            kit.block("fresh wood", at, (-0.2, -0.14, -0.14), (0.2, 0.14, -0.125))


# ---- what moves without a body in the model -----------------------------------------------------------


def _joined(parts):
    points, directions, uv, faces, first = [], [], [], [], 0
    for p, n, t, f in parts:
        points.append(p)
        directions.append(n)
        uv.append(t)
        faces.append(np.asarray(f) + first)
        first += len(p)
    return tuple(np.concatenate(a) for a in (points, directions, uv, faces))


def _grid(points, uv):
    """A closed or open net of points, with soft light from the outside."""
    rows, columns = points.shape[:2]
    n = np.cross(np.gradient(points, axis=1), np.gradient(points, axis=0))
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
    a = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    return points.reshape(-1, 3), n.reshape(-1, 3), uv.reshape(-1, 2), np.concatenate([np.column_stack([a, a + 1, a + columns + 1]), np.column_stack([a, a + columns + 1, a + columns])])


# along the shark: where, half its height, half its width, and how high its middle is
SHARK = np.array([(-0.70, 0.012, 0.010, 0.012), (-0.64, 0.030, 0.026, 0.010), (-0.54, 0.046, 0.036, 0.006), (-0.38, 0.084, 0.064, 0.0), (-0.18, 0.134, 0.108, -0.006), (0.05, 0.168, 0.140, -0.010),
                  (0.28, 0.172, 0.150, -0.010), (0.48, 0.150, 0.142, -0.006), (0.64, 0.118, 0.122, 0.0), (0.76, 0.084, 0.096, 0.006), (0.84, 0.052, 0.066, 0.012), (0.885, 0.026, 0.038, 0.016), (0.90, 0.003, 0.004, 0.018)])


def _fin(root, long, out, high, lean, tip, thick, shade=0.5):
    """A fin: it begins at `root` with the length `long`, goes `high` in the direction `out`, and leans back."""
    out = np.array(out, float) / np.linalg.norm(out)
    flat = np.cross(out, [1.0, 0, 0])
    t, a = np.linspace(0, 1, 9), np.linspace(0, 2 * math.pi, 25)
    rows = []
    for k in t:
        chord = long * (1 - k) ** 0.75 * (1 - tip) + tip * long
        front = -lean * k**1.15
        s = 0.5 + 0.5 * np.cos(a)  # 1 in front, 0 at the back
        wide = thick * (1 - 0.8 * k) * np.sin(a) * (0.35 + 0.65 * s) * (1 if k < 1 else 0.05)
        rows.append(np.array(root) + np.outer(front - chord * (1 - s), [1.0, 0, 0]) + np.outer(np.full_like(a, high * k), out) + np.outer(wide, flat))
    points = np.array(rows)
    uv = np.stack([np.broadcast_to(0.3 + 0.1 * np.cos(a), points.shape[:2]), np.broadcast_to(shade + 0.05 * np.sin(a), points.shape[:2])], -1)
    p, n, t, f = _grid(points, uv)
    middle = p.reshape(9, 25, 3).mean(1).repeat(25, 0)
    return p, np.where(((p - middle) * n).sum(1, keepdims=True) < 0, -n, n), t, f


def shark():
    """Points, directions, places on the surface, and triangles: the body with its fins, and then the teeth and the eyes."""
    x = np.concatenate([np.linspace(-0.70, 0.76, 50), np.linspace(0.78, 0.90, 14)])
    smooth = lambda k: np.convolve(np.interp(np.concatenate([x[:1].repeat(2), x, x[-1:].repeat(2)]), SHARK[:, 0], SHARK[:, k]), np.ones(5) / 5, "valid")
    high, wide, middle = smooth(1), smooth(2), smooth(3)
    a = np.linspace(0, 2 * math.pi, 49)
    down = -np.cos(a)
    points = np.stack([np.broadcast_to(x[:, None], (len(x), 49)), wide[:, None] * np.sin(a), middle[:, None] + high[:, None] * np.sign(down) * np.abs(down) ** 0.92 * np.where(down > 0, 1.0, 0.86)], -1)
    body = _grid(points, np.stack([np.broadcast_to(((x + 0.70) / 1.6)[:, None], (len(x), 49)), np.broadcast_to(a / (2 * math.pi), (len(x), 49))], -1))
    outward = body[0] - np.stack([points[..., 0], 0 * points[..., 0], np.broadcast_to(middle[:, None], points.shape[:2])], -1).reshape(-1, 3)
    body = (body[0], np.where((outward * body[1]).sum(1, keepdims=True) < 0, -body[1], body[1]), body[2], body[3])
    fins = [_fin((0.22, 0, 0.13), 0.30, (0, 0, 1), 0.25, 0.27, 0.10, 0.020), _fin((-0.42, 0, 0.055), 0.09, (0, 0, 1), 0.06, 0.07, 0.15, 0.007), _fin((-0.44, 0, -0.045), 0.09, (0, 0, -1), 0.06, 0.08, 0.15, 0.007),
            _fin((-0.60, 0, 0.0), 0.13, (0, 0, 1), 0.27, 0.27, 0.12, 0.014), _fin((-0.60, 0, 0.01), 0.12, (0, 0, -1), 0.19, 0.16, 0.12, 0.012)]
    for side in (1, -1):
        fins.append(_fin((0.44, side * 0.105, -0.085), 0.19, (0, side * 0.90, -0.42), 0.36, 0.20, 0.14, 0.016))
        fins.append(_fin((-0.20, side * 0.055, -0.085), 0.10, (0, side * 0.75, -0.6), 0.10, 0.08, 0.2, 0.008))
    extra = []
    for v in np.linspace(-0.125, 0.125, 25):  # teeth along the mouth, see surfaces.hide
        u = 0.905 - 3.4 * v**2
        sx, turn = u * 1.6 - 0.70, 2 * math.pi * v
        k = np.array([np.interp(sx, x, q) for q in (high, wide, middle)])
        out = np.array([0, k[1] * math.sin(turn), -k[0] * 0.86 * math.cos(turn)])
        at, out = np.array([sx, 0, k[2]]) + out, out / np.linalg.norm(out)
        ring = [at + 0.0055 * np.array([math.cos(q), 0, 0]) + 0.004 * math.sin(q) * np.cross(out, [1.0, 0, 0]) for q in np.linspace(0, 2 * math.pi, 7)]
        points = np.array([[p - 0.003 * out for p in ring], [at + 0.017 * out + [-0.004, 0, 0]] * 7])
        extra.append(_grid(points, np.full((2, 7, 2), 0.25)))
        extra.append((points.reshape(-1, 3), np.tile(out, (14, 1)), np.full((14, 2), 0.25), extra[-1][3][:, ::-1]))
    for side in (1, -1):
        b, c = np.meshgrid(np.linspace(0, 2 * math.pi, 13), np.linspace(-math.pi / 2, math.pi / 2, 9))
        ball = np.stack([np.cos(c) * np.cos(b), np.cos(c) * np.sin(b), np.sin(c)], -1)
        p = ball * 0.013 + [0.755, side * np.interp(0.755, x, wide) * 0.93, 0.030]
        extra.append((p.reshape(-1, 3), ball.reshape(-1, 3), np.full((117, 2), 0.75), _grid(p, np.zeros((9, 13, 2)))[3]))
    return _joined([body, *fins]), _joined(extra)


def island(seed=3):
    """A far island: a hill, a lower one beside it, and a beach. 260 m long, and seen from a kilometer away."""
    from env.surfaces import noise

    n = 120
    s = np.linspace(-1, 1, n)
    x, y = np.meshgrid(s, s)
    rough = noise(n, n, 1.5, seed)
    hills = 40 * np.exp(-(((x + 0.22) / 0.30) ** 2 + (y / 0.5) ** 2)) + 21 * np.exp(-(((x - 0.38) / 0.26) ** 2 + (y / 0.5) ** 2)) + 7 * np.exp(-((x / 0.8) ** 4 + (y / 0.7) ** 4))
    z = hills * (0.62 + 0.6 * rough) + 3.5 * noise(n, n, 0.7, seed + 1) * (hills > 4) - 3.0
    points = np.stack([x * 150, y * 80, z], -1)
    return _grid(points, np.stack([np.clip(z / 45, 0.02, 0.98), y * 0.5 + 0.5], -1))

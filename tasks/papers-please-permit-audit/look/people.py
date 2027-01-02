"""The travellers: six figures in winter clothes, made in code. They show nobody, and they do not follow the characters of the game.

places() tells from the events of a round who stands where. It is the only part that the film, the pictures, and the model share with the rules.
"""

import math

import mujoco
import numpy as np

from env import layout as lay
from env.rules import NUMBERS

GROUND = -0.95
AT_WINDOW = (lay.GLASS_X + 0.34, 0.0)
GONE = (0.0, 0.0, -30.0)
WAY_OUT = ((1.10, -0.45), (1.45, -1.30), (2.9, -3.0), (4.4, -6.0))  # past the barrier
LINE = tuple((1.95 + 0.55 * i, 0.22 + 0.08 * i) for i in range(4))  # the next ones in the line
# coat, its color, head cover, its color, skin, glasses
LOOKS = (
    ((0.20, 0.24, 0.30), "fur", (0.34, 0.24, 0.16), (0.62, 0.43, 0.33), False), ((0.42, 0.29, 0.18), "shawl", (0.52, 0.16, 0.14), (0.66, 0.47, 0.37), False),
    ((0.24, 0.30, 0.20), "cap", (0.22, 0.22, 0.25), (0.50, 0.34, 0.25), True), ((0.45, 0.42, 0.38), "fur", (0.16, 0.14, 0.13), (0.64, 0.45, 0.35), True),
    ((0.35, 0.14, 0.13), "shawl", (0.28, 0.34, 0.46), (0.56, 0.38, 0.29), True), ((0.14, 0.14, 0.15), "cap", (0.50, 0.40, 0.24), (0.66, 0.48, 0.38), False),
)


def along(path, share):
    """A place on a path of straight pieces, and the heading there."""
    path = np.asarray(path, float)
    steps = np.linalg.norm(np.diff(path, axis=0), axis=1)
    far = share * steps.sum()
    for a, b, step in zip(path, path[1:], steps):
        if far <= step or b is path[-1] or step == steps[-1]:
            k = min(1.0, far / step)
            return a + k * (b - a), math.atan2(*(b - a)[::-1])
        far -= step


def places(events, now, pace=1.0):
    """Everybody who can be seen now: number of the traveller from 0, x, y, heading, and whether they stand at the window with their hands on the ledge."""
    called, left, at_window, out = {}, {}, None, []
    for e in events:
        if e["t"] <= now + 1e-3:
            if e["event"] == "called":
                called[e["traveller"] - 1] = e["t"]
            elif e["event"] in ("judged_right", "citation"):
                left[e["traveller"] - 1] = e["t"]
    for who, since in called.items():
        if who in left:
            share = (now - left[who]) / 6.0
            if share < 1.0:
                (x, y), heading = along((AT_WINDOW, *WAY_OUT), share)
                out.append((who, x, y, heading, False))
            continue
        share = (now - since) / (pace * NUMBERS["walk"][1])
        if share < 1.0:
            share = share * share * (3 - 2 * share)
            (x, y), heading = along((LINE[0], (1.30, 0.28), AT_WINDOW), share)
            turned = max(0.0, (share - 0.7) / 0.3)  # the last steps turn to the window
            out.append((who, x, y, heading + turned * math.remainder(math.pi - heading, 2 * math.pi), False))
        else:
            out.append((who, *AT_WINDOW, math.pi, True))
    first = len(called)
    since = min((now - t for t in called.values()), default=10.0)
    for k, (x, y) in enumerate(LINE):  # they move up by one place when somebody is called
        behind = LINE[k + 1] if k + 1 < len(LINE) else (x + 0.55, y + 0.08)
        share = min(1.0, since / 2.0) if called else 1.0
        x, y = x + (1 - share) * (behind[0] - x), y + (1 - share) * (behind[1] - y)
        out.append((first + k, x, y, math.atan2(-y, AT_WINDOW[0] - x), False))
    return [one for one in out if one[0] < lay.TRAVELLERS]


def rings(rows, sides=36, folds=0.0, seed=0):
    """Ovals one above the other: height, half the width, half the depth, and how far forward. `folds` makes the cloth hang in waves toward the lower end."""
    dice = np.random.default_rng(seed).uniform(0, 6.28, 3)
    out, top, low = [], rows[-1][0], rows[0][0]
    for z, wide, deep, front in rows:
        k, ring = folds * (top - z) / (top - low), []
        for t in 2 * math.pi * np.arange(sides) / sides:
            r = 1 + k * (math.sin(5 * t + dice[0]) + 0.6 * math.sin(9 * t + dice[1]) + 0.3 * math.sin(2 * t + dice[2]))
            c, s = math.cos(t), math.sin(t)
            c, s = np.sign(c) * abs(c) ** 0.85, np.sign(s) * abs(s) ** 0.85
            ring.append((front + deep * r * c, wide * r * s, z))
        out.append(ring)
    return out


def finer(rows, times=4):
    """More ovals between the given ones, along smooth curves."""
    rows = np.asarray(rows, float)
    t, u = np.arange(len(rows)), np.linspace(0, len(rows) - 1, times * (len(rows) - 1) + 1)
    slope = np.gradient(rows, axis=0)
    i = np.minimum(u.astype(int), len(rows) - 2)
    k = (u - t[i])[:, None]
    return (2 * k**3 - 3 * k**2 + 1) * rows[i] + (k**3 - 2 * k**2 + k) * slope[i] + (3 * k**2 - 2 * k**3) * rows[i + 1] + (k**3 - k**2) * slope[i + 1]


def face_at(up, round_):
    """The surface of a head, from two angles: up from the chin to the crown, and around from the nose. x looks forward. In meters from the middle of the head."""
    c, s = math.cos(up), math.sin(up)
    x, y, z = c * math.cos(round_), c * math.sin(round_), s
    jaw = 1 - 0.20 * max(0.0, -s) ** 1.2
    px, py, pz = 0.098 * x * (1 - 0.06 * max(0.0, -s)), 0.076 * y * jaw, 0.118 * z
    bump = lambda y0, z0, wy, wz, high: high * math.exp(-((py - y0) / wy) ** 2 - ((pz - z0) / wz) ** 2) if x > 0 else 0.0
    px += bump(0, -0.018, 0.011, 0.017, 0.022) + bump(0, 0.008, 0.009, 0.020, 0.010)  # the nose and its bridge
    px += bump(0.031, 0.027, 0.022, 0.009, 0.006) + bump(-0.031, 0.027, 0.022, 0.009, 0.006)  # the brows
    px -= bump(0.031, 0.008, 0.015, 0.011, 0.010) + bump(-0.031, 0.008, 0.015, 0.011, 0.010)  # the sockets of the eyes
    px += bump(0.038, -0.022, 0.018, 0.018, 0.005) + bump(-0.038, -0.022, 0.018, 0.018, 0.005)  # the cheeks
    px += bump(0, -0.0405, 0.020, 0.0045, 0.0050) + bump(0, -0.0530, 0.017, 0.0055, 0.0060) + bump(0, -0.082, 0.018, 0.015, 0.006)  # the lips and the chin
    px -= bump(0, -0.0465, 0.022, 0.0022, 0.0030) + bump(0, -0.0670, 0.016, 0.0060, 0.0030)  # where the mouth closes, and the dent below it
    return px, py, pz


HEAD = 1.625  # m, the middle of the head above the ground


def head_cover(shapes, kind):
    """What keeps the head warm. Only the front between the brows and the scarf stays free."""
    cover = shapes["cover"]
    if kind == "shawl":
        rows = []
        for up in np.linspace(-1.25, 1.55, 26):
            row = []
            for t in np.linspace(0, 2 * math.pi, 44, endpoint=False):
                x, y, z = face_at(up, t)
                front = max(0.0, math.cos(t)) * math.cos(up)  # 1 at the nose
                free = max(0.0, min(1.0, (front - 0.70 + 0.10 * abs(up)) / 0.12)) if -0.9 < up < 0.62 else 0.0
                k = 1.16 + 0.012 * math.sin(7 * t + 4 * up) - 0.30 * free
                row.append((x * k - 0.006, y * k, HEAD + z * (1.10 if z > 0 else 1.0) + 0.004))
            rows.append(row)
        cover.skin(rows, closed=True)
        cover.tube([(0.085, -0.02, HEAD - 0.135), (0.105, 0.0, HEAD - 0.140), (0.085, 0.02, HEAD - 0.135)], [0.012, 0.022, 0.012])  # the knot
        cover.tube([(0.10, -0.01, HEAD - 0.145), (0.125, -0.03, HEAD - 0.19), (0.130, -0.04, HEAD - 0.25)], [(0.012, 0.007), (0.022, 0.006), (0.030, 0.004)])
        return
    low, high = (0.030, 0.175) if kind == "fur" else (0.040, 0.158)
    wide = 1.24 if kind == "fur" else 1.08
    rows = [(low, 0.076 * wide, 0.098 * wide, -0.004), (low + 0.035, 0.082 * wide, 0.104 * wide, -0.004), (low + 0.075, 0.078 * wide, 0.098 * wide, -0.005), (high - 0.018, 0.055 * wide, 0.072 * wide, -0.006), (high, 0.004, 0.005, -0.006)]
    cover.skin([[(x, y, HEAD + z) for x, y, z in ring] for ring in rings(finer(rows), folds=0.012 if kind == "fur" else 0.004)], closed=True)
    if kind == "fur":  # the flap in front, and the two over the ears
        front = [(0.100 * math.cos(t) * 1.20 + 0.002, 0.078 * math.sin(t) * 1.20, HEAD + 0.074) for t in np.linspace(-1.1, 1.1, 15)]
        cover.tube(front, [(0.014, 0.030)] * 15)
        for side in (-1, 1):
            cover.tube([(-0.012, side * 0.088, HEAD + 0.06), (-0.010, side * 0.090, HEAD), (-0.004, side * 0.084, HEAD - 0.06), (0.004, side * 0.070, HEAD - 0.10)], [(0.014, 0.045), (0.016, 0.048), (0.015, 0.042), (0.008, 0.024)])
    else:
        cover.tube([(0.098 * 1.13 * math.cos(t) - 0.004, 0.076 * 1.15 * math.sin(t), HEAD + 0.052) for t in np.linspace(0, 2 * math.pi, 33)], [(0.010, 0.019)] * 33)  # the turned-up edge


def figure(shapes, arms, number):
    """One person, standing on z = 0 and looking along x. `shapes` and `arms` are lists of Shape by material, `arms` once hanging and once on the ledge."""
    _, kind, _, _, glasses = LOOKS[number]
    coat, scarf, skin, dark = shapes["coat"], shapes["scarf"], shapes["skin"], shapes["dark"]
    size = 1.0 + 0.05 * math.sin(2.1 * number)  # how broad
    body = [(0.46, 0.235, 0.175, 0.0), (0.75, 0.222, 0.165, 0.0), (1.02, 0.205, 0.150, 0.0), (1.22, 0.206, 0.146, 0.0), (1.33, 0.212, 0.132, -0.004), (1.400, 0.214, 0.114, -0.008), (1.440, 0.178, 0.100, -0.010), (1.470, 0.122, 0.088, -0.008), (1.53, 0.070, 0.070, 0.0)]
    coat.skin(rings(finer([(z, size * w, size * d, f) for z, w, d, f in body]), 48, 0.045, number), closed=True)
    x = lambda z: float(np.interp(z, [b[0] for b in body], [size * b[2] for b in body]))
    edge = [(x(z) + 0.004, 0.012, z) for z in np.linspace(0.47, 1.40, 24)]
    coat.tube(edge, [(0.024, 0.005)] * 24, 8)  # where the coat closes, and its buttons
    for z in (0.85, 0.98, 1.11, 1.24):
        dark.tube([(x(z) + 0.004, -0.018, z), (x(z) + 0.011, -0.018, z), (x(z) + 0.0125, -0.018, z)], [0.012, 0.012, 0.002], 12)
    for side in (-1, 1):  # the collar lies open
        coat.tube([(-0.05, side * 0.088, 1.50), (0.040, side * 0.098, 1.475), (0.115, side * 0.070, 1.40), (0.140, side * 0.030, 1.30)], [(0.030, 0.010), (0.042, 0.010), (0.040, 0.009), (0.012, 0.006)])
        dark.tube([(0, side * 0.095, 0.55), (0.005, side * 0.095, 0.30), (0, side * 0.095, 0.10)], [0.080, 0.066, 0.056])  # trousers and boots
        dark.tube([(-0.075, side * 0.10, 0.05), (-0.03, side * 0.10, 0.055), (0.06, side * 0.10, 0.045), (0.15, side * 0.105, 0.035), (0.175, side * 0.105, 0.03)], [(0.030, 0.045), (0.050, 0.055), (0.052, 0.045), (0.045, 0.034), (0.010, 0.010)])
    # the head, and a scarf wound twice up to the chin
    grid = [[(px, py, HEAD + pz) for px, py, pz in (face_at(up, t) for t in np.linspace(0, 2 * math.pi, 64, endpoint=False))] for up in np.linspace(-1.5, 1.5, 48)]
    skin.skin(grid, closed=True)
    for high, r, thick in ((1.492, 0.100, 0.022), (1.528, 0.098, 0.020)):
        turn = [((r + 0.012 * math.cos(t)) * math.cos(t) - 0.004, 0.92 * r * math.sin(t), high + 0.010 * math.cos(t + high * 40)) for t in np.linspace(math.pi, 3 * math.pi, 41)]
        scarf.tube(turn, [(0.027 + 0.003 * math.sin(3 * t), thick + 0.004 * math.sin(5 * t)) for t in np.linspace(math.pi, 3 * math.pi, 41)], 12)
    scarf.tube([(0.108, 0.045, 1.50), (0.148, 0.055, 1.41), (0.163, 0.060, 1.30), (0.160, 0.060, 1.16)], [(0.030, 0.016), (0.042, 0.012), (0.046, 0.010), (0.046, 0.007)], 12)
    if kind == "cap":  # short hair from the temples to the neck, a little wider than the head there and hidden inside it in front
        rows = []
        for up in np.linspace(-0.40, 0.55, 10):
            behind = [max(0.0, min(1.0, (t_ - 1.50 + 0.5 * min(0.0, up)) / 0.16)) for t_ in (min(t, 2 * math.pi - t) for t in np.linspace(0, 2 * math.pi, 64, endpoint=False))]
            rows.append([(px * k, py * k, HEAD + pz) for (px, py, pz), k in ((face_at(up, t), 0.95 + 0.085 * b * min(1.0, 5 * (up + 0.40))) for t, b in zip(np.linspace(0, 2 * math.pi, 64, endpoint=False), behind))])
        dark.skin(rows, closed=True)
    line = [np.array(face_at(math.asin(-0.0465 / 0.118), math.asin(y / 0.076 / 0.92))) + (0.0002, 0, HEAD - 0.0015 * (y / 0.02) ** 2) for y in np.linspace(-0.021, 0.021, 13)]
    dark.tube(line, [0.0004 + 0.0009 * math.cos(1.5 * y) for y in np.linspace(-1, 1, 13)], 8)  # the closed mouth
    for side in (-1, 1):
        nostril = np.array(face_at(math.asin(-0.0285 / 0.118), side * 0.085)) + (0, 0, HEAD)
        dark.tube([nostril - (0.002, 0, 0), nostril + (0.0006, 0, 0)], [(0.0030, 0.0018), (0.0026, 0.0015)], 10)
        if kind == "cap":  # the ears, below the cap
            skin.tube([(-0.012, side * 0.074, HEAD + 0.022), (-0.014, side * 0.086, HEAD + 0.012), (-0.010, side * 0.086, HEAD - 0.010), (0.000, side * 0.075, HEAD - 0.026)], [(0.006, 0.010), (0.008, 0.014), (0.007, 0.012), (0.004, 0.007)], 12)
    for side in (-1, 1):  # eyes below heavy lids
        at = np.array(face_at(math.asin(0.008 / 0.118), side * 0.42)) + (0, 0, HEAD)
        at[0] -= 0.008
        ball = [[at + 0.0125 * np.array((math.cos(u) * math.cos(t), math.cos(u) * math.sin(t), math.sin(u))) for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)] for u in np.linspace(-1.5, 1.5, 9)]
        shapes["eye"].skin(ball, closed=True)
        iris = at + (0.0098, 0, -0.001)
        dark.tube([iris, iris + (0.0030, 0, 0), iris + (0.0034, 0, 0)], [0.0050, 0.0046, 0.0005], 14)
        lid = [at + 0.0137 * np.array((math.cos(u) * math.cos(t), math.cos(u) * math.sin(t), math.sin(u))) for u in (0.22,) for t in np.linspace(-1.3, 1.3, 11)]
        skin.tube(lid, [(0.0030, 0.0046)] * 11, 8)
        ups = [math.asin((0.029 - 9 * (y - 0.030) ** 2) / 0.118) for y in np.linspace(0.013, 0.050, 9)]
        brow = [np.array(face_at(up, side * math.asin(y / 0.076 / math.cos(up)))) + (0, 0, HEAD) for up, y in zip(ups, np.linspace(0.013, 0.050, 9))]
        dark.tube(brow, [0.0032 - 0.0016 * k / 8 for k in range(9)], 8)
        if glasses:
            shapes["wire"].tube([(0.103 - 0.10 * abs(0.031 + 0.021 * math.cos(t) - 0.02), side * (0.031 + 0.021 * math.cos(t)), HEAD + 0.006 + 0.019 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)], [0.0014] * 25, 8)
    if glasses:
        shapes["wire"].tube([(0.103, y, HEAD + 0.010 + 0.004 * math.cos(y * 150)) for y in np.linspace(-0.010, 0.010, 7)], [0.0014] * 7, 8)
    head_cover(shapes, kind)
    for (cloth, glove), ways in zip(arms, ((((-0.006, 0.168, 1.398), (-0.004, 0.222, 1.345), (0.012, 0.248, 1.12), (0.052, 0.252, 0.93), (0.075, 0.250, 0.86)), (0.085, 0.257, 0.83), (0.105, 0.250, 0.74)),
                                           (((-0.006, 0.168, 1.398), (-0.004, 0.222, 1.345), (0.018, 0.246, 1.12), (0.130, 0.198, 1.035), (0.215, 0.165, 1.015)), (0.235, 0.150, 1.01), (0.300, 0.090, 0.992)))):
        for side in (-1, 1):
            flip = lambda p: (p[0], side * p[1], p[2])
            path = finer(ways[0], 4)
            cloth.tube([flip(p) for p in path], [float(r) for r in np.interp(np.linspace(0, 1, len(path)), [0, 0.07, 0.25, 0.6, 1], [0.040, 0.058, 0.058, 0.050, 0.046])], 18)
            a, b = np.array(flip(ways[1])), np.array(flip(ways[2]))
            glove.tube([a - 0.3 * (b - a), a, a + 0.35 * (b - a), a + 0.75 * (b - a), b, b + 0.06 * (b - a)], [0.034, 0.036, (0.046, 0.028), (0.044, 0.024), (0.030, 0.018), (0.004, 0.004)], 14)
            thumb = a + 0.2 * (b - a)
            glove.tube([thumb, thumb + 0.35 * (b - a) + (0, -side * 0.030, 0.004), thumb + 0.60 * (b - a) + (0, -side * 0.030, 0.002)], [0.016, 0.014, 0.006], 10)


def blotches(skin, seed, size=128):
    """A picture of skin that a cold wind has made red in places: waves of several lengths, which fit together at the edges, and pores."""
    dice, (v, u) = np.random.default_rng(seed), np.mgrid[:size, :size] * 2 * math.pi / size
    red = sum(math.sqrt(1 / n) * np.sin(n * u * dice.integers(-2, 3) + n * v * dice.integers(1, 3) + dice.uniform(0, 6.28)) for n in (1, 2, 3, 5, 8)) / 3
    picture = np.asarray(skin) ** (1 / 2.2) * (1 + 0.05 * red[..., None] * (0.6, -1.0, -0.9) + dice.normal(0, 0.018, (size, size, 1)))
    return np.clip(255 * picture, 0, 255).round().astype(np.uint8)


def dress_people(d):
    """Adds the six figures, each with two pairs of arms. They wait out of sight until move() puts them somewhere."""
    for number, (coat, kind, cover, skin, _) in enumerate(LOOKS):
        tints = {"coat": ("coat", coat), "cover": ({"fur": "fur", "shawl": "coat", "cap": "knit"}[kind], cover), "scarf": ("knit", tuple(0.35 + 0.5 * c for c in cover[::-1]))}
        for name, (surface, tint) in tints.items():
            d.tinted(f"{name} {number}", surface, (*tint, 1))
        made = d.spec.add_texture(name=f"skin {number}", type=mujoco.mjtTexture.mjTEXTURE_2D, colorspace=mujoco.mjtColorSpace.mjCOLORSPACE_SRGB, width=128, height=128, nchannel=3)
        made.data = blotches(skin, number).tobytes()
        d.wide[f"skin {number}"] = 0.12
        d.spec.add_material(name=f"skin {number}", rgba=(1, 1, 1, 1), metallic=0.0, roughness=0.55).textures[int(mujoco.mjtTextureRole.mjTEXROLE_RGB)] = f"skin {number}"
        names = {"coat": f"coat {number}", "cover": f"cover {number}", "scarf": f"scarf {number}", "skin": f"skin {number}", "dark": "boots", "eye": "eye", "wire": "wire"}
        shapes, arms = {k: d.fresh(v)[v] for k, v in names.items()}, [(d.fresh(f"coat {number}")[f"coat {number}"], d.fresh("leather")["leather"]) for _ in range(2)]
        figure(shapes, arms, number)
        body = d.spec.worldbody.add_body(name=f"person {number}", pos=GONE)
        d.hang(body, {names[k]: shape for k, shape in shapes.items()})
        for word, (cloth, glove) in zip(("down", "up"), arms):
            limb = d.spec.worldbody.add_body(name=f"arms {word} {number}", pos=GONE)
            d.hang(limb, {f"coat {number}": cloth, "leather": glove})


def move(model, events, now):
    """Puts everybody where they are now. Two people who can be seen at once never share a figure, because no more than six can be seen."""
    where = {}
    for who, x, y, heading, waiting in places(events, now):
        where.setdefault(who % len(LOOKS), (x, y, heading, waiting, who))
    for number in range(len(LOOKS)):
        bodies = {word: model.body(f"{word} {number}").id for word in ("person", "arms down", "arms up")}
        for body in bodies.values():
            model.body_pos[body] = GONE
        if number in where:
            x, y, heading, waiting, who = where[number]
            step = 0.012 * abs(math.sin(6.0 * now)) if not waiting and who < len([e for e in events if e["event"] == "called" and e["t"] <= now + 1e-3]) else 0.0
            for word in ("person", "arms up" if waiting else "arms down"):
                model.body_pos[bodies[word]] = (x, y, GROUND + step)
                model.body_quat[bodies[word]] = (math.cos(heading / 2), 0, 0, math.sin(heading / 2))

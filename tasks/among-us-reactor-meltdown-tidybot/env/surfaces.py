"""Every surface of the ship, painted by code: color, bumps, roughness, and metal. Nothing is downloaded.

Each function returns three pictures: the color, the normal map, and occlusion, roughness, and metal in
one picture, which is the order that glTF uses.
"""

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def noise(height, width, slope, seed, stretch=(1.0, 1.0)):
    """Smooth noise from 0 to 1 that repeats without a seam. A larger slope gives larger spots."""
    rng = np.random.default_rng(seed)
    spectrum = np.fft.rfft2(rng.standard_normal((height, width)))
    fy, fx = np.fft.fftfreq(height)[:, None] * stretch[0] * height, np.fft.rfftfreq(width)[None] * stretch[1] * width
    size = np.hypot(fy, fx)
    size[0, 0] = 1
    field = np.fft.irfft2(spectrum * size**-slope, s=(height, width))
    low, high = np.percentile(field, (1, 99))
    return np.clip((field - low) / (high - low), 0, 1).astype(np.float32)


def ramp(x, low, high):
    return np.clip((x - low) / (high - low), 0, 1)


def mix(a, b, t):
    t = t[..., None] if np.ndim(t) == 2 else t
    return a * (1 - t) + b * t


def normals(depth, strength):
    """A normal map from heights, given in pixels."""
    dx = (np.roll(depth, -1, 1) - np.roll(depth, 1, 1)) * strength / 2
    dy = (np.roll(depth, -1, 0) - np.roll(depth, 1, 0)) * strength / 2
    n = np.dstack([-dx, dy, np.ones_like(depth)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def drawn(height, width, paint, blur=0):
    """A mask from 0 to 1 that is painted with the tools of Pillow."""
    from PIL import ImageFilter

    picture = Image.new("L", (width, height), 0)
    paint(ImageDraw.Draw(picture))
    if blur:
        picture = picture.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(picture, np.float32) / 255


def scratches(height, width, number, seed, longest=0.15):
    rng = np.random.default_rng(seed)

    def paint(draw):
        for _ in range(number):
            x, y, turn, long = rng.uniform(0, width), rng.uniform(0, height), rng.uniform(0, math.pi), rng.uniform(0.01, longest) * width
            draw.line([x, y, x + long * math.cos(turn), y + long * math.sin(turn)], fill=int(rng.uniform(60, 220)))

    return drawn(height, width, paint)


def finish(color, height, rough, metal, occlusion=None, strength=1.0):
    eight = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    flat = lambda a: np.broadcast_to(a, height.shape)
    occlusion = np.ones_like(height) if occlusion is None else occlusion
    return eight(color), eight(normals(height, strength)), eight(np.dstack([flat(occlusion), flat(rough), flat(metal)]))


STEEL, DARK = np.array([0.56, 0.57, 0.58]), np.array([0.10, 0.10, 0.11])


def painted(color, seed, n=1024, rows=2, wear=1.0, plates=True):
    """Painted sheet metal: plates with grooves and screws, chipped at the edges, with dirt that ran down. Small parts have no plates."""
    y, x = np.mgrid[0:n, 0:n] / n
    gap = np.minimum.reduce([x, 1 - x, (y * rows) % 1 / rows, (1 - (y * rows) % 1) / rows])
    groove = (1 - ramp(gap, 0.002, 0.006)) * plates
    edge = (1 - ramp(gap, 0.006, 0.05)) * plates
    spots, fine, large = noise(n, n, 1.1, seed), noise(n, n, 0.5, seed + 1), noise(n, n, 1.8, seed + 2)
    chips = ramp(spots + 0.28 * edge * wear + 0.15 * (fine - 0.5), 1.02, 1.05)
    runs = noise(n, n, 1.2, seed + 3, stretch=(0.12, 1.0)) * ramp(noise(n, n, 1.5, seed + 4), 0.35, 0.9)
    marks = scratches(n, n, int(70 * wear), seed + 5)

    def screw(draw):
        for row in range(rows):
            for u in (0.035, 0.5, 0.965):
                for v in (0.05, 0.95):
                    cx, cy, r = u * n, (row + v) / rows * n, 0.007 * n
                    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)

    heads = drawn(n, n, screw, 0.8) * plates
    base = np.array(color) * (0.9 + 0.16 * large[..., None]) * (0.97 + 0.06 * fine[..., None])
    base = mix(base, base * np.array([0.52, 0.47, 0.42]), np.clip(0.55 * runs + 0.35 * edge * large, 0, 1) * 0.8 * wear)
    base = mix(base, base * 1.35 + 0.05, marks * 0.35)
    base = mix(base, STEEL * (0.5 + 0.3 * fine[..., None]), chips)
    base = mix(base, STEEL * 0.8, heads)
    base = mix(base, DARK * 0.35, groove)
    height = 3.0 * (1 - groove) - 0.7 * chips + 1.6 * heads + 0.25 * fine - 0.3 * marks
    rough = np.clip(0.46 + 0.2 * (large - 0.5) + 0.25 * runs + 0.1 * (fine - 0.5) - 0.12 * chips - 0.1 * heads, 0.2, 0.95)
    return finish(base, height, rough, np.clip(chips * 0.9 + heads, 0, 1), 1 - 0.75 * groove)


def metal(seed, color=(0.60, 0.61, 0.63), rough=0.34, n=512, brushed=True):
    lines = noise(n, n, 0.35, seed, stretch=(1.0, 0.03) if brushed else (1, 1))
    large, marks = noise(n, n, 1.6, seed + 1), scratches(n, n, 60, seed + 2)
    base = np.array(color) * (0.86 + 0.16 * lines[..., None]) * (0.85 + 0.2 * large[..., None])
    return finish(mix(base, base * 1.25, marks * 0.5), 0.35 * lines - 0.4 * marks, np.clip(rough + 0.22 * (large - 0.5) + 0.12 * (lines - 0.5), 0.1, 1), 0.95)


def rubber(seed, color=(0.055, 0.057, 0.06), n=512):
    fine, large = noise(n, n, 0.3, seed), noise(n, n, 1.5, seed + 1)
    return finish(np.array(color) * (0.8 + 0.5 * large[..., None]) + 0.012 * fine[..., None], 0.9 * fine, 0.78 + 0.15 * (large - 0.5), 0.0)


def stripes(seed, n=512, bands=3):
    """Yellow and black warning paint, worn off in places."""
    y, x = np.mgrid[0:n, 0:n] / n
    black = (((x + y) * bands) % 1 > 0.5).astype(np.float32)
    worn = ramp(noise(n, n, 1.0, seed) + 0.1 * noise(n, n, 0.3, seed + 1), 0.86, 0.92)
    dirt = noise(n, n, 1.5, seed + 2)
    base = mix(np.array([0.80, 0.52, 0.05]), np.array([0.05, 0.05, 0.052]), black) * (0.72 + 0.32 * (1 - dirt[..., None]))
    return finish(mix(base, STEEL * 0.55, worn), 0.8 * (1 - worn), 0.5 + 0.2 * dirt, 0.85 * worn)


def _ground(width_m, height_m, per_m):
    w, h = int(width_m * per_m), int(height_m * per_m)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / per_m
    return w, h, x, y


def _dirt(h, w, seed):
    return noise(h, w, 1.7, seed), noise(h, w, 0.6, seed + 1), ramp(noise(h, w, 1.2, seed + 2), 0.55, 1.0)


def deck(width_m, height_m, seed, per_m=300, core=None):
    """Steel deck plates with a tread pattern. `core` is the place of the reactor, which gets a ring of warning paint."""
    w, h, x, y = _ground(width_m, height_m, per_m)
    large, fine, stains = _dirt(h, w, seed)
    gap = np.minimum(np.minimum(x % 1, 1 - x % 1), np.minimum(y % 1, 1 - y % 1))
    groove, edge = 1 - ramp(gap, 0.003, 0.007), 1 - ramp(gap, 0.01, 0.10)
    a, b = (x + y) / 0.05, (x - y) / 0.05  # a lozenge of raised bars that change direction from cell to cell
    cell = (np.floor(a) + np.floor(b)) % 2
    u, v = a % 1 - 0.5, b % 1 - 0.5
    bar = np.where(cell > 0, np.hypot(u / 0.40, v / 0.12), np.hypot(u / 0.12, v / 0.40))
    tread = (1 - ramp(bar, 0.75, 1.0)) * ramp(gap, 0.03, 0.035)
    tone = np.random.default_rng(seed).uniform(0.88, 1.1, (int(height_m) + 2, int(width_m) + 2))[y.astype(int), x.astype(int)]
    base = np.array([0.235, 0.25, 0.27]) * tone[..., None] * (0.75 + 0.4 * large[..., None])
    worn = np.clip(tread * (0.35 + 0.6 * fine), 0, 1)
    base = mix(base, STEEL * 0.72, worn * 0.75)
    metallic = 0.45 + 0.45 * worn
    rough = 0.52 - 0.16 * worn + 0.18 * (large - 0.5)
    # a walkway of grey paint with white edges leads to the doors
    middle = np.abs(y - height_m / 2)
    for low, high, color in ((0.62, 1.68, (0.30, 0.345, 0.37)), (0.58, 0.64, (0.72, 0.72, 0.68)), (1.66, 1.72, (0.72, 0.72, 0.68))):
        lane = ramp(middle, low, low + 0.004) * (1 - ramp(middle, high - 0.004, high)) * ramp(x, 1.35, 1.36)
        paint = lane * (1 - ramp(large * 0.6 + fine * 0.35 + 0.35 * tread + 0.2 * edge, 0.80, 0.95))
        base, metallic, rough = mix(base, np.array(color) * (0.8 + 0.25 * large[..., None]), paint * 0.92), metallic * (1 - paint), rough * (1 - paint) + 0.55 * paint
    if core:
        r, turn = np.hypot(x - core[0], y - core[1]), np.arctan2(y - core[1], x - core[0])
        ring = ramp(r, 0.60, 0.605) * (1 - ramp(r, 0.78, 0.785)) * (1 - ramp(large * 0.5 + fine * 0.45 + 0.25 * tread, 0.72, 0.9))
        black = (((turn / (2 * math.pi)) * 20 + r * 2.5) % 1 > 0.5).astype(np.float32)
        base, metallic = mix(base, mix(np.array([0.78, 0.50, 0.05]), DARK * 0.5, black), ring * 0.95), metallic * (1 - ring)
    base = mix(base, base * np.array([0.42, 0.38, 0.34]), np.clip(0.75 * stains * large + 0.45 * edge * fine, 0, 1))
    base = mix(base, DARK * 0.3, groove)
    return finish(base, 2.2 * (1 - groove) + 1.9 * tread + 0.12 * fine, np.clip(rough + 0.22 * stains, 0.22, 0.95), metallic * (1 - groove), 1 - 0.7 * groove)


def tiles(width_m, height_m, seed, colors, size=0.5, per_m=300, studs=False, gloss=0.42):
    """Floor tiles in two colors, with round studs for rubber tiles."""
    w, h, x, y = _ground(width_m, height_m, per_m)
    large, fine, stains = _dirt(h, w, seed)
    i, j = np.floor(x / size).astype(int), np.floor(y / size).astype(int)
    gap = np.minimum(np.minimum(x % size, size - x % size), np.minimum(y % size, size - y % size))
    groove = 1 - ramp(gap, 0.0015, 0.004)
    tone = np.random.default_rng(seed).uniform(0.9, 1.08, (j.max() + 1, i.max() + 1))[j, i]
    first, second = np.array(colors[0]), np.array(colors[1])
    base = np.where(((i + j) % 2)[..., None] > 0, first, second) * tone[..., None] * (0.84 + 0.24 * large[..., None]) * (0.97 + 0.06 * fine[..., None])
    bumps = np.zeros_like(x)
    if studs:
        step = size / 12
        r = np.hypot(x % step - step / 2, y % step - step / 2)
        bumps = (1 - ramp(r, 0.008, 0.012)) * ramp(gap, 0.01, 0.012)
        base = base * (0.9 + 0.22 * bumps[..., None])
    path = np.exp(-(((np.abs(y - height_m / 2) if height_m > 4 else np.minimum(y, height_m - y) * 0 + np.abs(y - (height_m - 1.2 if studs else 1.2))) / 0.55) ** 2))
    marks = scratches(h, w, int(w * h / 9000), seed + 7, longest=0.05)
    base = mix(base, base * np.array([0.5, 0.46, 0.41]), np.clip(0.6 * stains * large + 0.16 * path * fine + 0.25 * ramp(0.03 - gap, 0, 0.03) * large, 0, 1))
    base = mix(base, base * 0.55, marks * 0.35)
    base = mix(base, DARK * 0.5, groove * 0.9)
    rough = np.clip(gloss + 0.25 * (large - 0.5) + 0.2 * path * fine + 0.2 * stains, 0.15, 0.95)
    return finish(base, 1.8 * (1 - groove) + 1.5 * bumps + 0.08 * fine, rough, 0.0, 1 - 0.6 * groove)


# ---- signs and screens ------------------------------------------------------------------------------

INK = (235, 240, 242)


def words(draw, at, text, size, fill=INK, anchor="mm"):
    draw.text(at, text, font=ImageFont.load_default(size), fill=fill, anchor=anchor)


def _sign(draw, box, text, back, ink, small=None, band=None):
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, 14, fill=back, outline=tuple(int(c * 0.55) for c in back), width=5)
    if band:
        draw.rectangle([x0 + 12, y0 + 12, x0 + 44, y1 - 12], fill=band)
    middle = ((x0 + x1) / 2 + (18 if band else 0), (y0 + y1) / 2)
    words(draw, (middle[0], middle[1] - (16 if small else 0)), text, int((y1 - y0) * (0.40 if small else 0.52)), ink)
    if small:
        words(draw, (middle[0], y1 - 30), small, int((y1 - y0) * 0.19), ink)


SIGNS = {  # name: where it lies on the sheet of 2048 x 2048, in pixels
    "reactor": (0, 0, 768, 160), "control": (0, 176, 768, 336), "power": (0, 352, 768, 512), "mess": (0, 528, 768, 688),
    "hand": (800, 0, 1312, 128), "card": (800, 144, 1312, 272), "order": (800, 288, 1312, 416), "breaker": (800, 432, 1312, 560), "chute": (800, 576, 1312, 704),
    "danger": (1344, 0, 1664, 320), "volt": (1696, 0, 2016, 320), "badge": (1344, 352, 1696, 576), "one": (1344, 608, 1504, 768), "two": (1520, 608, 1680, 768), "three": (1696, 608, 1856, 768),
    "on": (1728, 352, 1856, 432), "off": (1728, 448, 1856, 528), "stand": (0, 720, 512, 1232), "poster": (544, 736, 992, 1344), "rota": (1024, 736, 1312, 1120), "label": (1344, 800, 1664, 992),
    "gauge": (1696, 800, 1952, 1056), "plan": (0, 1376, 1024, 2016), "arrow": (1056, 1376, 1568, 1632), "tape": (1056, 1664, 2016, 1760),
}


def signs():
    """One sheet with all signs, as they are printed on paper, foil, or enamel."""
    sheet = Image.new("RGB", (2048, 2048), (128, 128, 128))
    draw = ImageDraw.Draw(sheet)
    at = SIGNS
    _sign(draw, at["reactor"], "REACTOR BAY", (28, 62, 74), INK, band=(240, 140, 20))
    _sign(draw, at["control"], "CONTROL ROOM", (28, 62, 74), INK, band=(70, 200, 150))
    _sign(draw, at["power"], "POWER ROOM", (28, 62, 74), INK, band=(245, 200, 40))
    _sign(draw, at["mess"], "MESS HALL", (28, 62, 74), INK, band=(190, 130, 235))
    _sign(draw, at["hand"], "HAND CHECK", (232, 228, 214), (30, 32, 34), "hold until both lamps are green")
    _sign(draw, at["card"], "CREW CARD", (232, 228, 214), (30, 32, 34), "one steady pull, not too fast")
    _sign(draw, at["order"], "VALVE ORDER", (232, 228, 214), (30, 32, 34), "press 1, then 2, then 3")
    _sign(draw, at["breaker"], "MAIN BREAKER", (196, 40, 30), INK, "pull down to close")
    _sign(draw, at["chute"], "WASTE CHUTE", (232, 228, 214), (30, 32, 34), "hold down for three seconds")
    for name, mark in (("danger", "!"), ("volt", None)):
        x0, y0, x1, y1 = at[name]
        draw.rectangle(at[name], fill=(240, 236, 224))
        draw.polygon([(x0 + 160, y0 + 24), (x1 - 22, y1 - 40), (x0 + 22, y1 - 40)], fill=(22, 22, 22))
        draw.polygon([(x0 + 160, y0 + 58), (x1 - 52, y1 - 58), (x0 + 52, y1 - 58)], fill=(245, 190, 20))
        if mark:
            words(draw, (x0 + 160, y0 + 192), mark, 170, (22, 22, 22))
        else:
            draw.polygon([(x0 + p, y0 + q) for p, q in ((172, 100), (118, 196), (156, 196), (136, 256), (204, 160), (164, 160))], fill=(22, 22, 22))
    x0, y0, x1, y1 = at["badge"]
    draw.rounded_rectangle(at["badge"], 16, fill=(238, 240, 240))
    draw.rectangle([x0, y0 + 20, x1, y0 + 62], fill=(20, 110, 130))
    words(draw, (x0 + 176, y0 + 41), "CREW", 34)
    draw.rectangle([x0 + 24, y0 + 84, x0 + 124, y0 + 204], fill=(170, 186, 196))
    draw.ellipse([x0 + 50, y0 + 98, x0 + 98, y0 + 148], fill=(90, 74, 64))
    draw.pieslice([x0 + 34, y0 + 152, x0 + 114, y0 + 250], 180, 360, fill=(40, 74, 110))
    for k, long in enumerate((170, 130, 150)):
        draw.rectangle([x0 + 146, y0 + 92 + 26 * k, x0 + 146 + long, y0 + 102 + 26 * k], fill=(70, 74, 78))
    for k in range(34):
        draw.rectangle([x0 + 146 + 5 * k, y0 + 168, x0 + 148 + 5 * k + (k * 7) % 3, y0 + 206], fill=(20, 20, 20))
    for name, text in (("on", "ON"), ("off", "OFF")):
        draw.rectangle(at[name], fill=(30, 120, 60) if text == "ON" else (170, 34, 26))
        words(draw, ((at[name][0] + at[name][2]) / 2, (at[name][1] + at[name][3]) / 2), text, 50)
    x0, y0, x1, y1 = at["poster"]
    draw.rectangle(at["poster"], fill=(226, 218, 196))
    draw.rectangle([x0 + 20, y0 + 20, x1 - 20, y0 + 380], fill=(24, 52, 66))
    draw.ellipse([x0 + 120, y0 + 120, x0 + 430, y0 + 430], fill=(214, 120, 52))
    draw.rectangle([x0 + 20, y0 + 380, x1 - 20, y1 - 20], fill=(226, 218, 196))
    draw.polygon([(x0 + 90, y0 + 220), (x0 + 250, y0 + 130), (x0 + 220, y0 + 230)], fill=(236, 236, 230))
    words(draw, ((x0 + x1) / 2, y0 + 440), "NOBODY", 84, (24, 52, 66))
    words(draw, ((x0 + x1) / 2, y0 + 520), "WORKS ALONE", 56, (190, 74, 32))
    words(draw, ((x0 + x1) / 2, y0 + 576), "safety office", 28, (60, 60, 60))
    x0, y0, x1, y1 = at["rota"]
    draw.rectangle(at["rota"], fill=(240, 240, 234))
    words(draw, ((x0 + x1) / 2, y0 + 30), "SHIFT LIST", 34, (30, 30, 30))
    for row in range(11):
        draw.line([x0 + 16, y0 + 62 + 29 * row, x1 - 16, y0 + 62 + 29 * row], fill=(120, 124, 128), width=2)
        draw.line([x0 + 26, y0 + 78 + 29 * row, x0 + 90 + (row * 37) % 60, y0 + 78 + 29 * row], fill=(50, 60, 110), width=4)
        if row % 3:
            draw.line([x0 + 206, y0 + 80 + 29 * row, x0 + 214, y0 + 86 + 29 * row, x0 + 232, y0 + 68 + 29 * row], fill=(30, 130, 60), width=4)
    x0, y0, x1, y1 = at["label"]
    draw.rectangle(at["label"], fill=(206, 208, 204))
    for k in range(7):
        draw.rectangle([x0 + 18, y0 + 20 + 24 * k, x0 + 130 + (k * 53) % 150, y0 + 30 + 24 * k], fill=(60, 64, 66))
    x0, y0, x1, y1 = at["gauge"]
    draw.rectangle(at["gauge"], fill=(20, 21, 22))
    draw.ellipse([x0 + 4, y0 + 4, x1 - 4, y1 - 4], fill=(238, 236, 226))
    for k in range(21):
        turn = math.radians(135 + 270 * k / 20)
        reach = 84 if k % 5 else 72
        draw.line([x0 + 128 + 104 * math.cos(turn), y0 + 128 + 104 * math.sin(turn), x0 + 128 + reach * math.cos(turn), y0 + 128 + reach * math.sin(turn)], fill=(180, 30, 24) if k > 15 else (24, 24, 24), width=5)
    draw.line([x0 + 128, y0 + 128, x0 + 128 + 86 * math.cos(math.radians(300)), y0 + 128 + 86 * math.sin(math.radians(300))], fill=(200, 40, 20), width=7)
    draw.ellipse([x0 + 114, y0 + 114, x0 + 142, y0 + 142], fill=(40, 40, 40))
    x0, y0, x1, y1 = at["arrow"]
    draw.rectangle(at["arrow"], fill=(46, 50, 54))
    draw.polygon([(x0 + 40, y0 + 128), (x0 + 190, y0 + 30), (x0 + 190, y0 + 92), (x1 - 40, y0 + 92), (x1 - 40, y0 + 164), (x0 + 190, y0 + 164), (x0 + 190, y0 + 226)], fill=(226, 224, 210))
    color = np.asarray(sheet, np.float32) / 255
    dirt = noise(2048, 2048, 1.4, 91)
    color = mix(color, color * np.array([0.66, 0.60, 0.52]), ramp(dirt, 0.45, 1.0) * 0.6)
    return finish(color, 0.2 * noise(2048, 2048, 0.4, 92), 0.42 + 0.3 * dirt, 0.0)


SCREENS = {
    "core": (0, 0, 640, 400), "wave": (656, 0, 1296, 400), "ship": (1312, 0, 2032, 400), "list": (0, 416, 400, 1016), "power": (416, 416, 1056, 816), "hand": (1072, 416, 1392, 832), "hand_on": (1408, 416, 1728, 832),
    "one": (1744, 416, 1904, 576), "two": (1744, 592, 1904, 752), "three": (1744, 768, 1904, 928), "strip": (416, 832, 1056, 896), "clock": (416, 912, 736, 1016), "space": (0, 1040, 2048, 2048), "reader": (752, 912, 1056, 1016),
}


def _hand(draw, box, line, fill):
    """A hand with spread fingers, as an outline."""
    x0, y0, x1, y1 = box
    sx, sy = (x1 - x0) / 320, (y1 - y0) / 416
    place = lambda p, q: (x0 + p * sx, y0 + q * sy)
    for width, color in ((56, line), (44, fill)):
        for (ax, ay), (bx, by) in (((112, 230), (96, 110)), ((146, 220), (144, 80)), ((180, 222), (194, 92)), ((212, 240), (236, 130)), ((110, 300), (50, 236))):
            draw.line([place(ax, ay), place(bx, by)], fill=color, width=int(width * sx))
            for p, q in ((ax, ay), (bx, by)):
                c, r = place(p, q), width * sx / 2
                draw.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=color)
        grow = (width - 44) / 2
        draw.rounded_rectangle([*place(88 - grow, 210 - grow), *place(234 + grow, 350 + grow)], 46 * sx, fill=color)


def screens():
    """One sheet with everything that shines: screens, lit buttons, and the view into space."""
    sheet = Image.new("RGB", (2048, 2048), (0, 0, 0))
    draw = ImageDraw.Draw(sheet)
    at, rng = SCREENS, np.random.default_rng(5)
    teal, amber, red, dim = (70, 220, 205), (255, 176, 60), (255, 80, 60), (20, 66, 70)
    for name in ("core", "wave", "ship", "list", "power"):
        draw.rectangle(at[name], fill=(4, 16, 20), outline=dim, width=4)
    x0, y0, x1, y1 = at["core"]
    words(draw, (x0 + 24, y0 + 30), "CORE TEMPERATURE", 30, teal, "lm")
    for k in range(14):
        high = 60 + 150 * abs(math.sin(k * 0.7)) + rng.uniform(0, 40)
        draw.rectangle([x0 + 30 + 42 * k, y1 - 40 - high, x0 + 58 + 42 * k, y1 - 40], fill=red if high > 220 else amber if high > 160 else teal)
    draw.line([x0 + 20, y1 - 200, x1 - 20, y1 - 200], fill=amber, width=2)
    x0, y0, x1, y1 = at["wave"]
    words(draw, (x0 + 24, y0 + 30), "FIELD BALANCE", 30, teal, "lm")
    for k in range(1, 9):
        draw.line([x0 + 20, y0 + 50 + 38 * k, x1 - 20, y0 + 50 + 38 * k], fill=(10, 40, 44), width=1)
    for shift, color in ((0, teal), (1.4, amber)):
        draw.line([(x0 + 20 + k, y0 + 220 + 80 * math.sin(k / 34 + shift) * math.sin(k / 190 + shift)) for k in range(0, 600, 3)], fill=color, width=4)
    x0, y0, x1, y1 = at["ship"]  # the plan of this deck
    words(draw, (x0 + 24, y0 + 30), "DECK PLAN", 30, teal, "lm")
    px = lambda x, y: (x0 + 40 + (x + 3) * 42, y0 + 226 - y * 42)
    for a, b in (((-3, 3), (12, 3)), ((12, 3), (12, -3)), ((12, -3), (-3, -3)), ((-3, -3), (-3, 3)), ((4, 0), (9, 0)), ((4, 3), (4, 1.8)), ((4, .5), (4, -.5)), ((4, -1.8), (4, -3)), ((9, 3), (9, 1.8)), ((9, .5), (9, -.5)), ((9, -1.8), (9, -3))):
        draw.line([px(*a), px(*b)], fill=teal, width=5)
    for spot, color in (((-2.5, 0), red), ((5, 2.4), amber), ((7.5, 2.4), amber), ((5, -2.4), amber), ((7.5, -2.4), amber)):
        c = px(*spot)
        draw.ellipse([c[0] - 9, c[1] - 9, c[0] + 9, c[1] + 9], fill=color)
    x0, y0, x1, y1 = at["list"]
    words(draw, (x0 + 24, y0 + 34), "SYSTEMS", 34, teal, "lm")
    for k, name in enumerate(("air", "water", "heat", "engine", "doors", "lights", "core", "waste", "radio")):
        words(draw, (x0 + 30, y0 + 92 + 54 * k), name, 30, (150, 220, 215), "lm")
        draw.rounded_rectangle([x1 - 130, y0 + 76 + 54 * k, x1 - 30, y0 + 108 + 54 * k], 8, fill=amber if name in ("core", "waste") else (40, 170, 110))
    x0, y0, x1, y1 = at["power"]
    words(draw, (x0 + 24, y0 + 30), "MAIN BUS", 30, amber, "lm")
    for k in range(4):
        cx, cy = x0 + 90 + 152 * k, y0 + 190
        draw.arc([cx - 62, cy - 62, cx + 62, cy + 62], 135, 405, fill=(70, 50, 20), width=14)
        draw.arc([cx - 62, cy - 62, cx + 62, cy + 62], 135, 135 + 60 + 50 * k, fill=amber, width=14)
        words(draw, (cx, cy), f"{38 + 13 * k}", 38, amber)
        words(draw, (cx, cy + 92), f"line {k + 1}", 26, (170, 130, 70))
    for name, line, fill, back in (("hand", (90, 210, 255), (8, 46, 66), (3, 18, 28)), ("hand_on", (150, 255, 190), (20, 120, 64), (4, 38, 22))):
        draw.rectangle(at[name], fill=back)
        _hand(draw, at[name], line, fill)
    for name, text in (("one", "1"), ("two", "2"), ("three", "3")):
        draw.rectangle(at[name], fill=(18, 92, 150))
        words(draw, ((at[name][0] + at[name][2]) / 2, (at[name][1] + at[name][3]) / 2), text, 118, (226, 246, 255))
    draw.rectangle(at["strip"], fill=(255, 255, 255))
    draw.rectangle(at["clock"], fill=(6, 8, 8))
    words(draw, (at["clock"][0] + 160, at["clock"][1] + 52), "06:42", 88, red)
    draw.rectangle(at["reader"], fill=(6, 20, 16))
    words(draw, (at["reader"][0] + 152, at["reader"][1] + 52), "PULL CARD", 46, (110, 255, 170))
    picture = np.asarray(sheet, np.float32) / 255
    picture[1040:2048] = _space(1008, 2048)
    picture[:1030] *= (0.86 + 0.14 * (np.arange(1030) % 4 > 0))[:, None, None]  # the lines of a screen
    return (np.clip(picture, 0, 1) * 255).astype(np.uint8)


def _space(height, width):
    """Stars, a little dust, and a planet with clouds, lit from the left."""
    rng = np.random.default_rng(12)
    sky = np.zeros((height, width, 3), np.float32)
    for number, low, high in ((5000, 0.05, 0.3), (700, 0.3, 0.9)):
        y, x = rng.integers(0, height, number), rng.integers(0, width, number)
        sky[y, x] = (rng.uniform(low, high, number)[:, None] * np.array([1, 0.96, 0.9]))
    for _ in range(40):
        y, x = rng.integers(2, height - 2), rng.integers(2, width - 2)
        sky[y - 1:y + 2, x] = sky[y, x - 1:x + 2] = 0.9
    dust = noise(height, width, 1.8, 3)
    sky += (ramp(dust, 0.5, 1) ** 2)[..., None] * np.array([0.05, 0.035, 0.08])
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    cx, cy, radius = width * 0.64, height * 1.02, height * 0.72
    u, v = (x - cx) / radius, (y - cy) / radius
    inside = np.clip(1 - u * u - v * v, 0, 1)
    z = np.sqrt(inside)
    light = np.clip(-0.62 * u - 0.55 * v + 0.48 * z, 0, 1)
    land, cloud = noise(height, width, 1.7, 21), noise(height, width, 1.35, 22, stretch=(1.0, 0.45))
    ground = mix(np.array([0.05, 0.16, 0.30]), np.array([0.34, 0.25, 0.15]), ramp(land, 0.52, 0.6))
    ground = mix(ground, np.array([0.92, 0.93, 0.95]), ramp(cloud, 0.55, 0.85) * 0.85)
    edge = ramp(np.hypot(u, v), 1.0, 0.994)
    rim = np.exp(-np.abs(np.hypot(u, v) - 1.0) / 0.018) * np.clip(-0.62 * u - 0.55 * v + 0.35, 0, 1)
    return np.clip(mix(sky, ground * (light * 1.15)[..., None], edge) + rim[..., None] * np.array([0.25, 0.5, 0.85]), 0, 1)

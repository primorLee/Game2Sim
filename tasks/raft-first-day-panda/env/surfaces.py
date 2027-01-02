"""Every surface of the raft, painted by code: color, bumps, roughness, and metal. Nothing is downloaded.

Each function returns three pictures: the color, the normal map, and occlusion, roughness, and metal in
one picture, which is the order that glTF uses.
"""

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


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


STEEL = np.array([0.56, 0.57, 0.58])
RUST, DEEP_RUST = np.array([0.36, 0.155, 0.055]), np.array([0.13, 0.055, 0.03])


def wood(seed, tone=(0.46, 0.36, 0.25), paint=None, n=1024, left=0.5, grey=0.5):
    """Boards that lay in the sun and the salt for years. The grain runs along x. `paint` is the color of an old coat, and `left` is how much of it is still there."""
    fibre, fine = noise(n, n, 0.95, seed, stretch=(0.045, 1.0)), noise(n, n, 0.45, seed + 1, stretch=(0.02, 1.0))
    large, spots = noise(n, n, 1.7, seed + 2), noise(n, n, 1.25, seed + 3, stretch=(0.35, 1.0))
    rings = 0.5 + 0.5 * np.sin(2 * math.pi * (9 * np.mgrid[0:n, 0:n][0] / n + 2.2 * noise(n, n, 1.9, seed + 4, stretch=(0.25, 1.0))))
    cracks = ramp(noise(n, n, 0.8, seed + 5, stretch=(0.018, 1.0)), 0.86, 0.97)
    knots = np.zeros((n, n), np.float32)
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n] / n
    for _ in range(7):
        r = np.hypot((x - rng.uniform(0.1, 0.9)) / 2.2, y - rng.uniform(0.05, 0.95)) / rng.uniform(0.010, 0.018)
        knots = np.maximum(knots, np.exp(-(r**2)) + 0.4 * np.exp(-((r - 1.6) ** 2) * 5))
    bleached = np.array([0.50, 0.475, 0.43])
    base = mix(np.array(tone), bleached, np.clip(grey * (0.35 + 0.9 * large), 0, 1)) * (0.62 + 0.38 * fibre[..., None] + 0.16 * fine[..., None]) * (0.86 + 0.16 * rings[..., None])
    base = mix(base, base * np.array([0.50, 0.42, 0.36]), np.clip(0.75 * knots + 0.35 * ramp(spots, 0.6, 1.0), 0, 1))
    base = mix(base, base * 0.22, cracks)
    height = 1.5 * fibre + 0.7 * fine + 0.5 * rings - 2.6 * cracks - 0.5 * knots
    rough = np.clip(0.80 + 0.12 * (fibre - 0.5) + 0.1 * (large - 0.5), 0.5, 1)
    if paint:
        coat = ramp(0.55 * spots + 0.30 * large + 0.22 * (1 - fibre) - 0.25 * cracks + left - 0.5, 0.50, 0.56)
        color = np.array(paint) * (0.80 + 0.22 * large[..., None]) * (0.94 + 0.10 * fine[..., None])
        base, height, rough = mix(base, color, coat * 0.94), height * (1 - 0.55 * coat) + 1.6 * coat, rough - 0.16 * coat
    return finish(base, height, rough, 0.0, 1 - 0.6 * cracks, strength=0.9)


def bark(seed, tone=(0.33, 0.25, 0.17), n=512):
    """The logs under the deck, wet and green at the waterline."""
    long, fine, large = noise(n, n, 1.05, seed, stretch=(0.16, 1.0)), noise(n, n, 0.5, seed + 1, stretch=(0.3, 1.0)), noise(n, n, 1.6, seed + 2)
    base = np.array(tone) * (0.45 + 0.75 * long[..., None]) * (0.85 + 0.3 * fine[..., None])
    base = mix(base, np.array([0.10, 0.15, 0.07]), ramp(large, 0.45, 0.95) * 0.55)
    return finish(base, 5.0 * long + 1.0 * fine, 0.62 + 0.25 * (1 - large), 0.0, 0.55 + 0.45 * long)


def rope(seed, tone=(0.62, 0.50, 0.32), n=256):
    """Three twisted strands. x goes around the rope, and y along it."""
    y, x = np.mgrid[0:n, 0:n] / n
    strand = np.abs(np.sin(math.pi * (2 * x + 4 * y)))
    fibre = noise(n, n, 0.5, seed)
    base = np.array(tone) * (0.35 + 0.65 * strand[..., None] ** 0.6) * (0.75 + 0.4 * fibre[..., None])
    return finish(base, 7 * strand**0.7 + 1.2 * fibre, 0.92, 0.0, 0.35 + 0.65 * strand**0.6)


def metal(seed, color=STEEL, rough=0.36, n=512, rust=0.0, soot=0.0):
    """Sheet metal with scratches. `rust` and `soot` go from 0 to 1."""
    lines, fine, large = noise(n, n, 0.35, seed, stretch=(1.0, 0.05)), noise(n, n, 0.45, seed + 1), noise(n, n, 1.6, seed + 2)
    spots, marks = noise(n, n, 1.15, seed + 3), scratches(n, n, 90, seed + 4)
    base = np.array(color) * (0.84 + 0.14 * lines[..., None]) * (0.82 + 0.24 * large[..., None])
    base = mix(base, base * 1.25, marks * 0.5)
    eaten = ramp(0.75 * spots + 0.35 * large + 0.12 * fine, 1.02 - 0.72 * rust, 1.12 - 0.62 * rust) if rust else np.zeros((n, n))
    brown = mix(DEEP_RUST, RUST, np.clip(0.25 + 0.8 * fine, 0, 1)) * (0.7 + 0.6 * noise(n, n, 1.0, seed + 5)[..., None])
    base = mix(base, brown, eaten)
    black = np.clip(soot * (0.55 + 0.9 * (large - 0.3)), 0, 1)
    base = mix(base, np.array([0.022, 0.02, 0.018]), black)
    height = 0.3 * lines - 0.4 * marks + eaten * (0.8 + 1.6 * fine)
    return finish(base, height, np.clip(rough + 0.2 * (large - 0.5) + 0.45 * eaten + 0.35 * black, 0.12, 1), np.clip(0.96 - eaten - 0.8 * black, 0, 1))


def plastic(seed, color, n=512, fade=0.5, band=None):
    """Plastic that faded in the sun, with scratches, and with algae and dried salt. `band` is a stripe of another color, from and to in v."""
    fine, large, spots = noise(n, n, 0.45, seed), noise(n, n, 1.7, seed + 1), noise(n, n, 1.1, seed + 2)
    marks = scratches(n, n, 160, seed + 3, longest=0.10)
    base = np.broadcast_to(np.array(color), (n, n, 3)).copy()
    if band:
        v = 1 - np.mgrid[0:n, 0:n][0] / n
        base = mix(base, np.array(band[2]), ((v > band[0]) & (v < band[1]) & (spots < 0.86)).astype(np.float32))
    base = mix(base, base * 0.62 + 0.30, fade * np.clip(0.2 + 0.8 * large, 0, 1)) * (0.94 + 0.08 * fine[..., None])
    base = mix(base, np.array([0.72, 0.72, 0.68]), 0.35 * ramp(spots, 0.72, 1.0) + 0.35 * marks)
    base = mix(base, np.array([0.17, 0.20, 0.09]), 0.55 * ramp(noise(n, n, 1.3, seed + 4), 0.72, 1.0))
    return finish(base, 0.35 * fine - 0.7 * marks + 0.5 * ramp(spots, 0.75, 1), 0.40 + 0.3 * large + 0.2 * marks, 0.0)


def enamel(seed, color=(0.86, 0.85, 0.80), n=512):
    """White enamel with black chips, as on old camping dishes."""
    spots, fine, large = noise(n, n, 1.0, seed), noise(n, n, 0.4, seed + 1), noise(n, n, 1.7, seed + 2)
    chip = ramp(spots, 0.965, 0.985)
    halo = ramp(spots, 0.90, 0.98) * (1 - chip)
    base = np.array(color) * (0.93 + 0.08 * large[..., None])
    base = mix(mix(base, np.array([0.52, 0.30, 0.14]), halo * 0.5), np.array([0.05, 0.042, 0.038]), chip)
    return finish(base, 1.5 * (1 - chip) + 0.1 * fine, 0.17 + 0.12 * large + 0.5 * chip, 0.0)


def cloth(seed, color=(0.60, 0.53, 0.40), n=512, threads=72, stripe=None):
    """Woven canvas, with stains."""
    y, x = np.mgrid[0:n, 0:n] / n
    a, b = np.abs(np.sin(math.pi * threads * x)), np.abs(np.sin(math.pi * threads * y))
    over = (np.floor(threads * x) + np.floor(threads * y)) % 2
    weave = np.where(over > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a))
    large, fine = noise(n, n, 1.6, seed), noise(n, n, 0.5, seed + 1)
    base = np.broadcast_to(np.array(color), (n, n, 3)).copy()
    if stripe:
        base = mix(base, np.array(stripe), ((x * 6) % 1 < 0.22).astype(np.float32))
    base = base * (0.55 + 0.45 * weave[..., None]) * (0.78 + 0.3 * large[..., None]) * (0.9 + 0.15 * fine[..., None])
    return finish(base, 2.2 * weave, 0.93, 0.0, 0.6 + 0.4 * weave)


def straw(seed, color=(0.60, 0.47, 0.25), n=512, rows=14):
    """A woven mat of flat leaves."""
    y, x = np.mgrid[0:n, 0:n] / n * rows
    over = (np.floor(x) + np.floor(y)) % 2
    u, v = np.where(over > 0, x, y) % 1, np.where(over > 0, y, x) % 1
    hump = np.sin(math.pi * u) ** 0.5 * (0.45 + 0.55 * np.sin(math.pi * v))
    along, across = noise(n, n, 0.5, seed, stretch=(0.06, 1.0)), noise(n, n, 0.5, seed + 1, stretch=(1.0, 0.06))
    tone = np.random.default_rng(seed).uniform(0.72, 1.12, (rows, rows))[y.astype(int) % rows, x.astype(int) % rows]
    base = np.array(color) * (tone * (0.35 + 0.65 * hump) * (0.75 + 0.4 * np.where(over > 0, across, along)))[..., None]
    return finish(base, 5 * hump, 0.86, 0.0, 0.4 + 0.6 * hump)


def coals(seed, n=512):
    """Burning charcoal: the color, and the glow between the pieces."""
    rng = np.random.default_rng(seed)
    points = rng.uniform(0, 1, (130, 2))
    y, x = np.mgrid[0:n, 0:n] / n
    first, second, which = np.full((n, n), 9.0), np.full((n, n), 9.0), np.zeros((n, n), int)
    for k, (px, py) in enumerate(points):
        dx, dy = np.abs(x - px), np.abs(y - py)
        d = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy))
        closer = d < first
        second = np.where(closer, first, np.minimum(second, d))
        first, which = np.where(closer, d, first), np.where(closer, k, which)
    gap = ramp(second - first, 0.0, 0.05)
    heat = rng.uniform(0, 1, len(points))[which]
    fine = noise(n, n, 0.7, seed + 1)
    ash = ramp(fine * 0.7 + 0.5 * heat, 0.55, 1.0)[..., None]
    color = np.array([0.03, 0.027, 0.025]) * (1 - ash) + np.array([0.42, 0.40, 0.38]) * ash
    glow = np.clip((1 - gap) * 1.1 + 0.55 * ramp(heat, 0.55, 1.0) * fine, 0, 1)
    light = np.dstack([glow, 0.30 * glow**1.5, 0.05 * glow**2.5])
    return (*finish(color, 9 * gap + 1.5 * fine, 0.95, 0.0, 0.5 + 0.5 * gap), (np.clip(light, 0, 1) * 255).astype(np.uint8))


def leaf(seed, color=(0.17, 0.27, 0.07), n=256):
    """A palm leaf. Its ribs run along x, and its tips are dry."""
    y, x = np.mgrid[0:n, 0:n] / n
    ribs = np.abs(np.sin(math.pi * 9 * y))
    dry = ramp(noise(n, n, 1.4, seed) + 0.5 * x, 0.65, 1.2)
    base = mix(np.array(color), np.array([0.42, 0.33, 0.13]), dry) * (0.7 + 0.3 * ribs[..., None]) * (0.8 + 0.3 * noise(n, n, 0.6, seed + 1, stretch=(0.1, 1.0))[..., None])
    return finish(base, 2.5 * ribs, 0.58 + 0.2 * dry, 0.0)


def skin(seed, n=512, roasted=False):
    """The skin of a potato, with eyes and earth, or brown from the fire with the marks of the grid."""
    fine, large, spots = noise(n, n, 0.6, seed), noise(n, n, 1.6, seed + 1), noise(n, n, 1.1, seed + 2)
    eyes = ramp(spots, 0.93, 0.99)
    base = np.array([0.60, 0.43, 0.23]) * (0.78 + 0.3 * large[..., None]) * (0.85 + 0.22 * fine[..., None])
    base = mix(base, np.array([0.24, 0.15, 0.08]), np.clip(eyes + 0.45 * ramp(large, 0.6, 1.0) * fine, 0, 1))
    if roasted:
        x = np.mgrid[0:n, 0:n][1] / n
        bars = ramp(np.abs((x * 8) % 1 - 0.5) + 0.10 * (fine - 0.5), 0.20, 0.10)
        base = base * np.array([0.62, 0.42, 0.28]) * (0.75 + 0.5 * large[..., None])
        base = mix(base, np.array([0.030, 0.018, 0.012]), np.clip(0.92 * bars + 0.6 * ramp(large, 0.72, 1.0), 0, 1))
    return finish(base, 1.2 * fine - 4 * eyes, 0.78, 0.0)


def hide(seed, n=1024):
    """The skin of the shark. x goes from the tail to the nose, and y around it from the belly over the back to the belly."""
    h = n // 2
    y, x = np.mgrid[0:h, 0:n].astype(np.float32)
    back = np.sin(math.pi * y / h)  # 1 on the back
    blotch, fine = noise(h, n, 1.5, seed), noise(h, n, 0.4, seed + 1)
    dark = ramp(back + 0.16 * (blotch - 0.5), 0.42, 0.62)
    base = mix(np.array([0.60, 0.61, 0.59]), np.array([0.215, 0.25, 0.275]), dark) * (0.82 + 0.28 * blotch[..., None]) * (0.95 + 0.08 * fine[..., None])

    def cuts(draw):  # five gills on each side, and old scars
        for side in (0.27, 0.73):
            for k in range(5):
                u = (0.765 - 0.016 * k) * n
                draw.line([u, (side - 0.05) * h, u - 6, (side + 0.045) * h], fill=255, width=4)
        rng = np.random.default_rng(seed)
        for _ in range(9):
            u, v = rng.uniform(0.25, 0.85) * n, rng.uniform(0.3, 0.7) * h
            draw.line([u, v, u + rng.uniform(-50, 50), v + rng.uniform(-22, 22)], fill=90, width=2)

    marks = drawn(h, n, cuts, 0.8)
    u, v = x / n, np.minimum(y, h - y) / h  # the mouth is a bow on the belly
    bow = np.abs(u - 0.905 + 3.4 * v**2)
    base = mix(base, np.array([0.16, 0.035, 0.035]), (1 - ramp(bow, 0.012, 0.018)) * (1 - ramp(v, 0.135, 0.15)))
    return finish(mix(base, base * 0.25, marks), 0.5 * fine - 2.5 * marks, 0.34 + 0.12 * blotch, 0.0)

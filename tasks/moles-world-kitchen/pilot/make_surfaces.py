"""Makes the worn metal and enamel surfaces of the kitchen, one square meter each: python pilot/make_surfaces.py
Writes <name>_{rgb,normal,orm}.jpg into env/scenery. All are our own, and they repeat without a seam.
It reads the scans beige_wall_001 and oak_veneer_01 from there. Nothing else needs them, so they are not in the folder any
more: get them from Poly Haven and run pilot/pack_scenery.py first, and delete them again at the end."""
from pathlib import Path

import numpy as np
from PIL import Image

OUT, N = Path(__file__).resolve().parent.parent / "env" / "scenery", 1024
rng = np.random.default_rng(7)
fx, fy = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N)


def noise(size, stretch=(1, 1), rough=1.0):
    """Hills about 1/size of the picture wide, between 0 and 1."""
    f = np.hypot(fx / stretch[0], fy / stretch[1])
    amp = np.where(f > 0, 1 / (1 + (f / size) ** (1 + rough)), 0)
    v = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * amp).real
    lo, hi = np.percentile(v, (1, 99))
    return np.clip((v - lo) / (hi - lo), 0, 1)


def scratches(count, long=(40, 260), slant=.25):
    out = np.zeros((N, N))
    for _ in range(count):
        x, y, a, n = rng.uniform(0, N), rng.uniform(0, N), rng.normal(0, slant) + rng.integers(2) * np.pi / 2, int(rng.uniform(*long))
        t = np.arange(n)
        bend = np.cumsum(rng.normal(0, .002, n))
        out[(y + np.cumsum(np.sin(a + bend))).astype(int) % N, (x + np.cumsum(np.cos(a + bend))).astype(int) % N] = rng.uniform(.3, 1)
    return out


step = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1)
mix = lambda a, b, k: a + (b - a) * (k[..., None] if np.ndim(k) and np.ndim(a + b) == 3 or np.ndim(k) else k)
flat = lambda *c: np.ones((N, N, 3)) * np.array(c)


def save(name, rgb, rough, metal, height=None, deep=1.0):
    z = np.zeros((N, N)) if height is None else height
    dx, dy = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) * deep, (np.roll(z, -1, 0) - np.roll(z, 1, 0)) * deep
    n = np.stack([-dx, dy, np.ones_like(z)], 2)
    n = n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5
    orm = np.stack([np.ones((N, N)), np.broadcast_to(rough, (N, N)), np.broadcast_to(metal, (N, N))], 2)
    srgb = np.where(rgb <= .0031, rgb * 12.92, 1.055 * np.clip(rgb, 1e-6, 1) ** (1 / 2.4) - .055)
    for kind, v in (("rgb", srgb), ("normal", n), ("orm", orm)):
        Image.fromarray((np.clip(v, 0, 1) * 255).astype(np.uint8)).save(OUT / f"{name}_{kind}.jpg", quality=90)


def enamel(name, color, chips):
    """Glass on iron: even, a little dull where it was wiped, with brown grease and dark chips."""
    wipe, grease, big = noise(9), step(noise(5), .62, .95) * noise(60), noise(4)
    chip = step(noise(26, rough=.6), chips, chips + .012)
    halo = step(noise(26, rough=.6), 2, 3)
    rgb = mix(flat(*color) * (.92 + .14 * big[..., None]), flat(.16, .085, .03), .16 * grease)
    rgb = mix(rgb, flat(.030, .024, .020), chip)
    rgb = mix(rgb, flat(.35, .33, .30), .12 * scratches(50))
    save(name, rgb, np.clip(.17 + .20 * wipe + .35 * grease + .45 * chip, 0, 1), 0, -chip + .15 * noise(14), 1.2)


brush, smudge = noise(300, (.03, 1), .2), noise(7)
spots = step(noise(40), .86, .97)
steel = flat(.56, .565, .57) * (.94 + .035 * brush + .05 * smudge)[..., None]
save("steel", mix(mix(steel, flat(.30, .27, .22), .10 * step(noise(5), .6, 1)), flat(.75, .75, .75), .18 * scratches(200)),
     np.clip(.24 + .08 * brush + .14 * smudge + .10 * spots, 0, 1), .80, brush * .10 + scratches(200) * .12, .4)
grain, soot = noise(220, rough=.4), noise(6)
save("iron", mix(flat(.028, .027, .027) * (.7 + .6 * grain[..., None]), flat(.13, .065, .03), .06 * step(noise(8), .72, 1)), .48 + .30 * soot, .15, grain, .7)
enamel("red_enamel", (.27, .030, .022), .996)
enamel("stove_top", (.018, .018, .019), .9995)
enamel("dark_enamel", (.19, .020, .015), .997)


def lacquer(name, color):
    """Old paint on sheet metal, as on a fridge: the fine ripple of sprayed paint, wiped marks, fingerprints, hairlines, and a few chips."""
    wipe, big, print_ = noise(6, (2, .6)), noise(3), step(noise(22), .78, 1)
    chip = step(noise(30, rough=.6), .9994, .9999)
    rgb = mix(flat(*color) * (.84 + .24 * big[..., None] + .05 * noise(120)[..., None]), flat(.30, .25, .17), .16 * step(noise(5), .55, 1) * noise(50))
    rgb = mix(mix(rgb, flat(.80, .80, .76), .16 * scratches(90)), flat(.20, .17, .15), .8 * chip)
    save(name, rgb, np.clip(.16 + .24 * wipe + .22 * print_ + .4 * chip, 0, 1), 0, .10 * noise(90, rough=1.5) - .6 * chip, .5)


def painted_wood(name, color):
    """Paint on boards: the grain shows through, with strokes of the brush and worn spots where wood comes out."""
    src = np.asarray(Image.open(OUT / "oak_veneer_01_rgb.jpg").convert("RGB"), float).mean(2) / 255
    grain, stroke, worn = (src - src.min()) / np.ptp(src), noise(160, (1, .04), .3), step(noise(9, rough=.5), .992, .9995)
    rgb = flat(*color) * (.70 + .20 * grain + .14 * stroke + .16 * noise(4))[..., None]
    rgb = mix(mix(rgb, flat(.22, .17, .10), .22 * step(noise(5), .6, 1) * noise(40)), flat(.30, .19, .10), .75 * worn * (.4 + .6 * grain))
    save(name, rgb, np.clip(.36 + .18 * noise(8) + .3 * worn, 0, 1), 0, .7 * grain + .35 * stroke - .5 * worn, 1.6)


def glazed(name, color, tiles=10):
    """Small hand made tiles: each with its own shade and a slightly uneven glaze."""
    u, v = np.meshgrid(np.arange(N) / N * tiles, np.arange(N) / N * tiles)
    near = np.minimum(np.minimum(u % 1, 1 - u % 1), np.minimum(v % 1, 1 - v % 1))
    joint, soft = 1 - step(near, .018, .035), step(near, .02, .14)
    shade = rng.uniform(.68, 1.18, (tiles, tiles))[v.astype(int), u.astype(int)]
    rgb = mix(flat(*color) * (shade * (.86 + .22 * noise(30)))[..., None], flat(.52, .48, .42), joint)
    save(name, rgb, np.clip(.12 + .08 * noise(40) + .7 * joint, 0, 1), 0, 2.5 * soft + .5 * noise(26), 1.3)


lacquer("fridge", (.27, .39, .47))
painted_wood("mint", (.44, .58, .50))
glazed("lilac", (.42, .37, .46))
lacquer("drinks", (.075, .13, .21))


def slabs(name, color, seam, tiles=2, wide=.006):
    """Large tiles of pale stone with faint veins, each of another shade, and sunken joints."""
    u, v = np.meshgrid(np.arange(N) / N * tiles, np.arange(N) / N * tiles)
    near = np.minimum(np.minimum(u % 1, 1 - u % 1), np.minimum(v % 1, 1 - v % 1))
    joint = 1 - step(near, wide * .7, wide * 1.3)
    shade = rng.uniform(.90, 1.05, (tiles, tiles))[(v.astype(int), u.astype(int))]
    rgb, line = np.zeros((N, N, 3)), np.zeros((N, N))
    for a in range(tiles):
        for b in range(tiles):
            here = (v.astype(int) == a) & (u.astype(int) == b)
            hill = noise(5, (1.6, .7)) + .25 * noise(30)
            line[here] = np.exp(-((hill - .62) / .018) ** 2)[here]
            rgb[here] = (flat(*color) * (.86 + .22 * noise(6)[..., None] + .05 * noise(90)[..., None]))[here]
    rgb = mix(rgb * shade[..., None], flat(.40, .29, .20), .30 * line)
    rgb = mix(rgb, flat(*seam), joint)
    save(name, rgb, np.clip(.33 + .16 * noise(8) + .45 * joint, 0, 1), 0, -joint * 1.0 + .05 * noise(60), 1.4)


slabs("stone_floor", (.56, .44, .34), (.34, .26, .20))


def weave(name, color):
    """Woven linen, 1.4 mm a thread, washed unevenly."""
    u, v = np.meshgrid(np.arange(N), np.arange(N))
    warp, weft = np.sin(u * 2 * np.pi * 256 / N) ** 2, np.sin(v * 2 * np.pi * 256 / N) ** 2
    over = np.where((u // 2 + v // 2) % 2, warp, weft) * (.7 + .6 * noise(200, (.05, 1)) * noise(200, (1, .05)))
    save(name, flat(*color) * (.62 + .45 * over + .30 * noise(5))[..., None] + .012, .93, 0, over, .8)


weave("cloth_plum", (.17, .125, .165))
weave("cloth_rose", (.40, .24, .20))


def towel():
    """Woven cotton with two red stripes on each side, as wide as the towel."""
    u, v = np.meshgrid(np.arange(N), np.arange(N))
    warp, weft = np.sin(u * np.pi * 64 / N) ** 2, np.sin(v * np.pi * 64 / N) ** 2
    over = np.where((u // 16 + v // 16) % 2, warp, weft)
    x = u / N
    red = ((np.abs(x - .16) < .030) | (np.abs(x - .25) < .012) | (np.abs(x - .84) < .030) | (np.abs(x - .75) < .012)).astype(float)
    rgb = mix(flat(.62, .57, .48), flat(.34, .050, .042), red) * (.66 + .30 * over + .22 * noise(5))[..., None]
    save("towel", mix(rgb, flat(.30, .22, .12), .20 * step(noise(4), .7, 1)), .94, 0, over, .8)


towel()
# plaster in a light color, from the scan
wall = (np.asarray(Image.open(OUT / "beige_wall_001_rgb.jpg").convert("RGB"), float) / 255) ** 2.2
tone = wall.mean(2, keepdims=True) / wall.mean()
trowel = noise(14, (1.8, .7))  # the strokes with which it was spread
save("plaster", np.clip(tone * (np.array([.68, .53, .36]) * (.86 + .10 * trowel + .14 * noise(4))[..., None]), 0, 1), np.clip(.78 + .14 * noise(9), 0, 1), 0, 1.2 * tone[..., 0] + 1.0 * trowel + .1 * noise(90), .45)
# the brown crust of roast meat, darker where it touched the iron
burn = noise(9)
save("crust", np.clip(mix(flat(.30, .105, .030), flat(.045, .016, .008), step(burn, .45, .95)) * (.75 + .5 * noise(70)[..., None]), 0, 1), np.clip(.28 + .3 * noise(20), 0, 1), 0, noise(50) + .6 * burn, 1.5)
# dark wood from the oak scan: stained, with the same grain
src = np.asarray(Image.open(OUT / "oak_veneer_01_rgb.jpg").convert("RGB"), float) / 255
lin = src ** 2.2
grey = lin.mean(2, keepdims=True)
save("walnut", np.clip((grey / grey.mean()) ** 1.7 * np.array([.120, .052, .024]) * (.8 + .4 * noise(5)[..., None]), 0, 1), np.clip(.36 + .22 * noise(12), 0, 1), 0, grey[..., 0] / grey.max(), 1.0)
save("honey", np.clip((grey / grey.mean()) ** .95 * np.array([.42, .205, .080]) * (.85 + .3 * noise(5)[..., None]), 0, 1), np.clip(.34 + .2 * noise(12), 0, 1), 0, grey[..., 0] / grey.max(), 1.0)
print("made", sum(p.stat().st_size for p in OUT.iterdir()) // 10 ** 6, "MB in scenery")

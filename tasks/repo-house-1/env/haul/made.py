"""Makes more surfaces out of the photographs: worn paint in other colours, used lacquer, fire, smoke and soot, and
what one sees through a window. get_assets.py calls it once, after the downloads.
"""

from __future__ import annotations

import functools
from pathlib import Path

import numpy as np

from haul.stuff import ROOT, THIN

# Worn paint in other colours than the photographed one: "worn_metal_red" and so on. Rust and wood keep their colour.
COATS = {  # photograph, and what tells paint from the rest: the share of one colour of light, and between which values it turns into paint
    "worn_metal": ("PaintedMetal009", lambda r, g, b: g / r, (0.60, 0.84)),  # much rust
    "used_metal": ("rusty_metal_02", lambda r, g, b: b / r, (0.50, 0.72)),  # some rust
    "peeling_wood": ("wood_peeling_paint_weathered", lambda r, g, b: b / r, (0.72, 0.95)),  # much bare wood
    "painted_wood": ("blue_painted_planks", lambda r, g, b: b / r, (0.80, 0.98)),  # planks, worn at their edges
}


COLOURS = {
    "turquoise": "4f958c", "teal": "2c5d5c", "red": "8e2f26", "brick": "7c3a2b", "ochre": "bd8832", "yellow": "d6a02a", "orange": "bf6426", "cream": "d3c9b2",
    "blue": "3f6283", "navy": "26364a", "green": "3e6344", "olive": "5d6240", "black": "2a2a2b", "grey": "7f8385", "pink": "b98a86",
}


def _repaint(photo: Path, share, limits, goal: str, out: Path) -> None:
    from PIL import Image

    seen = (np.asarray(Image.open(photo).convert("RGB")).astype(np.float32) / 255) ** 2.2
    r, g, b = (np.maximum(seen[..., k], 1e-3) for k in range(3))
    t = np.clip((share(r**0.4545, g**0.4545, b**0.4545) - limits[0]) / (limits[1] - limits[0]), 0, 1)
    paint_ = (t * t * (3 - 2 * t))[..., None]
    light = seen.mean(axis=2, keepdims=True)
    usual = float((light * paint_).sum() / max(float(paint_.sum()), 1.0))
    wanted = np.array([int(goal[i : i + 2], 16) / 255 for i in (0, 2, 4)], dtype=np.float32) ** 2.2
    made = paint_ * wanted * (light / usual) ** 0.85 + (1 - paint_) * seen
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((255 * np.clip(made, 0, 1) ** 0.4545).astype(np.uint8)).save(out, quality=92)


def coat(kind: str, colour: str, base: dict) -> tuple[str, dict]:
    photo, share, limits = COATS[kind]
    name = f"{kind}_{colour}"
    file = ROOT / "made" / name / "Diffuse.jpg"
    if not file.exists():
        _repaint(ROOT / base["diffuse"], share, limits, COLOURS[colour], file)
    return name, base | {"diffuse": file.relative_to(ROOT).as_posix(), "colour": _code(_average(file, True))}


def lacquer() -> tuple[str, dict]:
    """White lacquer after a year of work, put together from photographs of what gathers on a smooth surface: fingerprints, dirt that
    was wiped away, scratches and small chips. They take some of its white and, more than that, of its shine."""
    from PIL import Image

    def photo(name: str, turned: int = 0) -> np.ndarray:
        grey = np.asarray(Image.open(ROOT / "more" / name / "Opacity.jpg").convert("L").resize((1024, 1024))).astype(np.float32)
        return np.rot90(grey / np.quantile(grey, 0.995), turned).clip(0, 1)

    prints, wiped, scratched, chips = photo("Fingerprints002"), photo("SurfaceImperfections003", 1), photo("Scratches003"), photo("SurfaceImperfections013")
    chips = np.clip((chips - 0.35) / 0.4, 0, 1)
    white = 0.86 * (1 - 0.05 * prints) * (1 - 0.10 * wiped) * (1 - 0.22 * scratched) * (1 - 0.32 * chips)
    colour = white[..., None] * (1 - np.array([0.0, 0.012, 0.05]) * (0.4 + wiped[..., None]))  # dirt is a little brown
    rough = (0.22 + 0.16 * prints + 0.16 * wiped + 0.25 * scratched + 0.25 * chips).clip(0, 1)
    folder = ROOT / "made" / "used_lacquer"
    folder.mkdir(parents=True, exist_ok=True)
    Image.fromarray((255 * colour.clip(0, 1) ** 0.4545).astype(np.uint8)).save(folder / "Diffuse.jpg", quality=93)
    Image.fromarray((255 * np.dstack([np.ones_like(rough), rough, np.zeros_like(rough)])).astype(np.uint8)).save(folder / "arm.jpg", quality=93)
    return "used_lacquer", _surface(folder / "Diffuse.jpg", None, folder / "arm.jpg", (0.42, 0.42))


HEATS = {
    "wood_fire": ((0.0, 0.0, 0.0), (0.030, 0.002, 0.0), (0.42, 0.045, 0.003), (1.0, 0.24, 0.018), (1.0, 0.52, 0.10), (1.0, 0.84, 0.44)),
    "green_fire": ((0.0, 0.0, 0.0), (0.0, 0.020, 0.012), (0.006, 0.20, 0.085), (0.045, 0.62, 0.24), (0.24, 0.93, 0.50), (0.78, 1.0, 0.84)),
}


def _heat(seed: int, wide: int = 400, high: int = 640, tongues: int = 9) -> np.ndarray:
    from PIL import Image
    from scipy import ndimage

    rng = np.random.default_rng(seed)

    def noise(up: int, across: int) -> np.ndarray:
        y, x = np.meshgrid(np.linspace(1, up + 1, high), np.linspace(1, across + 1, wide), indexing="ij")
        return ndimage.map_coordinates(rng.uniform(-1, 1, (up + 3, across + 3)), [y, x], order=3, mode="nearest")

    photo = np.asarray(Image.open(ROOT / "models/brass_candleholders/textures/brass_candleholders_flame_diff_1k.jpg").convert("L")).astype(float) / 255
    photo = ndimage.gaussian_filter((photo + photo[:, ::-1]) / 2, 6)
    y, x = np.meshgrid(np.linspace(1, 0, high), np.linspace(-1, 1, wide), indexing="ij")
    found = np.zeros((high, wide))
    for k in range(tongues):
        tall = (0.94, 0.78, 0.66)[k] if k < 3 else rng.uniform(0.26, 0.58)
        at = (0.04, -0.27, 0.30)[k] * rng.uniform(0.8, 1.2) if k < 3 else rng.uniform(-0.48, 0.48)
        broad = (0.60, 0.50, 0.46)[k] if k < 3 else rng.uniform(0.28, 0.46)
        up = np.clip(y / tall, 0, 1.3)
        flow = up**1.1 * (0.30 * noise(5, 1) + 0.13 * noise(9, 3)) + (0.3 + up) * 0.045 * noise(20, 8)
        s = (x - at * (1 - 0.45 * up) + flow) / (broad * (1 + 0.25 * noise(6, 1)))
        t = y / tall + 0.07 * noise(6, 5) * up
        one = ndimage.map_coordinates(photo, [(0.93 - 0.90 * t) * 1023, (0.5 + 0.21 * s) * 1023], order=1, mode="constant")
        found = 1 - (1 - found) * (1 - rng.uniform(0.45, 0.8) * one)
    streaks = np.clip(noise(7, 11) + 0.6 * noise(15, 18), 0, 1)
    inside = np.clip((0.86 - np.abs(x)) / 0.16, 0, 1) * np.clip((1 - y) / 0.05, 0, 1)
    return np.clip(found * (1.02 - 0.42 * y) - 0.55 * np.clip(y - 0.12, 0, 1) * streaks, 0, 1) * inside


def burning(kind: str, k: int) -> tuple[str, dict]:
    from PIL import Image

    name, heat = f"{kind}_{k}", _heat(k)
    light = np.stack([np.interp(heat, (0.0, 0.10, 0.30, 0.52, 0.74, 1.0), [c[i] for c in HEATS[kind]]) for i in range(3)], axis=2)
    there = np.clip(2.2 * heat, 0, 1)
    file, cut = (ROOT / "made" / name / f"{word}.png" for word in ("Diffuse", "Opacity"))
    file.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((255 * np.clip(light / np.maximum(there, 0.05)[..., None], 0, 1) ** 0.4545).astype(np.uint8)).save(file)
    Image.fromarray((255 * THIN * there + 0.5).astype(np.uint8)).save(cut)
    where = file.relative_to(ROOT).as_posix()
    usual = (light * heat[..., None]).sum(axis=(0, 1)) / heat.sum()
    return name, {"diffuse": where, "cut": cut.relative_to(ROOT).as_posix(), "soft": True, "shine": where, "strength": 1.0, "colour": _code(usual**0.4545), "rough": 0.9, "metal": 0.0, "wide": [0.625, 1.0]}


def puff(kind: str, k: int, wide: int = 512) -> tuple[str, dict]:
    """A ball of fire or a cloud of smoke, with the lumps that hot gas makes as it rolls over itself, or the soot that a blast
    leaves on a floor."""
    from PIL import Image
    from scipy import ndimage

    rng, name = np.random.default_rng([k, len(kind)]), f"{kind}_{k}"

    def noise(cells: int) -> np.ndarray:
        at = np.linspace(1, cells + 1, wide)
        return ndimage.map_coordinates(rng.uniform(-1, 1, (cells + 3, cells + 3)), np.meshgrid(at, at, indexing="ij"), order=3, mode="nearest")

    y, x = np.meshgrid(np.linspace(1, -1, wide), np.linspace(-1, 1, wide), indexing="ij")
    aside, up = (0.20 * noise(3) + 0.10 * noise(7) + 0.035 * noise(17) for _ in range(2))
    waves = [np.abs(noise(c)) for c in (4, 8, 17, 35)]
    lumps = sum(0.55**i * ((1 - w) ** 2 if kind == "fireball" else np.sqrt(w)) for i, w in enumerate(waves)) / 1.9  # veins of fire, or heaps of smoke
    lumps = ndimage.map_coordinates(lumps, [(1 - (y + 0.6 * up)) / 2 * (wide - 1), ((x + 0.6 * aside) + 1) / 2 * (wide - 1)], order=1, mode="nearest")
    body = np.clip((0.80 - np.hypot(x + aside, y + up)) / 0.34, 0, 1) * np.clip((0.97 - np.maximum(np.abs(x), np.abs(y))) / 0.08, 0, 1)
    folder = ROOT / "made" / name
    folder.mkdir(parents=True, exist_ok=True)
    file, cut = folder / "Diffuse.png", folder / "Opacity.png"
    where = {"diffuse": file.relative_to(ROOT).as_posix(), "cut": cut.relative_to(ROOT).as_posix(), "soft": True, "rough": 1.0, "metal": 0.0, "wide": [1.0, 1.0]}
    if kind == "soot":
        far, turn = np.hypot(x, y), np.arctan2(y, x) / (2 * np.pi)
        rays = sum(share * ndimage.map_coordinates(rng.uniform(-1, 1, (a, r)), [turn * a, far * (r - 1)], order=1, mode="grid-wrap") for a, r, share in ((13, 3, 0.45), (41, 3, 0.35), (127, 4, 0.20)))
        there, thick = np.clip(1.10 - far * (1.35 - 0.85 * rays) + 0.12 * noise(9) + 0.10 * noise(60), 0, 1) * np.clip((0.99 - far) / 0.15, 0, 1), 0.94
        light, usual = np.clip(0.010 + 0.006 * noise(40), 0.002, 1)[..., None] * np.array([1.0, 0.90, 0.80]), np.array([0.010, 0.009, 0.008])
    elif kind == "fireball":
        heat = np.clip(body**0.6 * (1.75 * lumps - 0.22), 0, 1)
        light = np.stack([np.interp(heat, (0.0, 0.10, 0.30, 0.52, 0.74, 1.0), [c[i] for c in HEATS["wood_fire"]]) for i in range(3)], axis=2)
        there, thick, usual = np.clip(2.2 * body, 0, 1), 0.30, (light * heat[..., None]).sum(axis=(0, 1)) / heat.sum()
        light = np.clip(light / np.maximum(there, 0.05)[..., None], 0, 1)
        where |= {"shine": where["diffuse"], "strength": 1.0}
    else:
        there, thick = np.clip(1.5 * body - 0.45 * (1 - lumps), 0, 1), 0.24
        light = np.clip(0.04 + 0.75 * lumps**1.5, 0, 1)[..., None] * np.array([1.0, 0.95, 0.90])
        usual = (light * there[..., None]).sum(axis=(0, 1)) / there.sum()
    Image.fromarray((255 * light**0.4545).astype(np.uint8)).save(file)
    Image.fromarray((255 * thick * there + 0.5).astype(np.uint8)).save(cut)
    return name, where | {"colour": _code(usual**0.4545)}


# Cut out of photographs of everything around a place: what one sees through a door or a window. For each the photograph,
# towards where (degrees to the right of its middle) and how far up, the metres that it fills, across and up, and how many
# degrees there are from its left to its right. They shine by themselves, for it is lighter there.
VIEWS = {
    "saloon_inside": ("cowboy_town_saloon", 124, 0, (0.94, 1.98), 40),
    "saloon_left": ("cowboy_town_saloon", -60, 9, (0.36, 0.68), 26),
    "saloon_right": ("cowboy_town_saloon", 146, 9, (0.36, 0.68), 26),
    "night_park": ("moonless_golf", 60, 6, (1.0, 1.4), 40),
    "night_trees": ("moonless_golf", 0, 6, (1.0, 1.4), 40),
    "night_hills": ("rogland_clear_night", 60, 10, (1.0, 1.4), 40),
    "winter_wood": ("snowy_hillside", -100, 4, (1.0, 1.4), 40),
    "winter_valley": ("snowy_hillside", 40, 4, (1.0, 1.4), 40),
    "winter_park": ("snowy_field", -20, 4, (1.0, 1.4), 40),
    "night_garden": ("moonless_golf", 8, 8, (5.84, 2.0), 100),  # behind a whole wall of glass
    "winter_forest": ("snowy_hillside", -96, 9, (5.84, 2.0), 100),
    "winter_slope": ("snowy_hillside", 178, 9, (5.84, 2.0), 100),
}


@functools.cache
def _around(name: str) -> np.ndarray:
    """A .hdr photograph of everything around a place, as linear red, green and blue: a row for every height."""
    _, _, rest = (ROOT / "skies" / f"{name}.hdr").read_bytes().partition(b"\n\n")
    size, _, body = rest.partition(b"\n")
    _, high, _, wide = size.split()
    raw, out, at = np.frombuffer(body, dtype=np.uint8), np.empty((int(high), 4, int(wide)), dtype=np.uint8), 0
    for row in out:
        at += 4  # says how long the row is
        for line in row:
            x = 0
            while x < len(line):
                n = int(raw[at])
                if n > 128:  # the same value many times
                    line[x : x + n - 128] = raw[at + 1]
                    x, at = x + n - 128, at + 2
                else:
                    line[x : x + n] = raw[at + 1 : at + 1 + n]
                    x, at = x + n, at + 1 + n
    return out[:, :3].transpose(0, 2, 1).astype(np.float32) * np.exp2(out[:, 3].astype(np.float32) - 136.0)[..., None]


def _view(photo: str, to: float, up: float, size, across: float, out: Path, wide: int = 640) -> None:
    from PIL import Image

    seen, tall = _around(photo), size[1] / size[0]
    x, y = np.meshgrid(np.linspace(-1, 1, wide), np.linspace(tall, -tall, round(wide * tall)))
    far, a = 1 / np.tan(np.radians(across) / 2), np.radians(up)
    ahead, z = far * np.cos(a) - y * np.sin(a), far * np.sin(a) + y * np.cos(a)
    u = (np.arctan2(x, ahead) / (2 * np.pi) + to / 360 + 0.5) * seen.shape[1] - 0.5
    v = np.clip((0.5 - np.arctan2(z, np.hypot(x, ahead)) / np.pi) * seen.shape[0] - 0.5, 0, seen.shape[0] - 1.001)
    i, j = np.floor(u).astype(int), v.astype(int)
    p, q = (u - i)[..., None], (v - j)[..., None]
    i, n = i % seen.shape[1], seen.shape[1]
    picture = (1 - q) * ((1 - p) * seen[j, i] + p * seen[j, (i + 1) % n]) + q * ((1 - p) * seen[j + 1, i] + p * seen[j + 1, (i + 1) % n])
    picture = picture / max(float(np.quantile(picture.mean(axis=2), 0.75)), 1e-6) * 0.42
    picture = picture * (1 + picture / 4) / (1 + picture)  # lamps in it do not burn out all at once
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((255 * np.clip(picture, 0, 1) ** 0.4545).astype(np.uint8)).save(out, quality=93)


def look_through(name: str) -> tuple[str, dict]:
    photo, to, up, size, across = VIEWS[name]
    file = ROOT / "made" / name / "Diffuse.jpg"
    _view(photo, to, up, size, across, file, max(640, round(300 * size[0])))
    where = file.relative_to(ROOT).as_posix()
    return name, {"diffuse": where, "shine": where, "strength": 0.5, "colour": _code(_average(file, True)), "rough": 0.9, "metal": 0.0, "wide": list(size)}


def _average(path: Path, linear: bool) -> np.ndarray:
    from PIL import Image

    picture = Image.open(path)
    picture.draft("RGB", (256, 256))
    values = np.asarray(picture.convert("RGB").resize((128, 128))).astype(float) / 255
    return (values**2.2).mean(axis=(0, 1)) ** (1 / 2.2) if linear else values.mean(axis=(0, 1))


def _code(colour) -> str:
    return "".join(f"{round(255 * min(max(float(c), 0), 1)):02x}" for c in colour)


def pack(folder: Path) -> Path | None:
    """The second library keeps corners, roughness and metal in files of their own."""
    from PIL import Image

    goal = folder / "arm.jpg"
    if goal.exists():
        return goal
    if not (folder / "Roughness.jpg").exists():
        return None
    rough = Image.open(folder / "Roughness.jpg").convert("L")
    shade = Image.open(folder / "AmbientOcclusion.jpg").convert("L") if (folder / "AmbientOcclusion.jpg").exists() else Image.new("L", rough.size, 255)
    metal = Image.open(folder / "Metalness.jpg").convert("L") if (folder / "Metalness.jpg").exists() else Image.new("L", rough.size, 0)
    Image.merge("RGB", [p.resize(rough.size) for p in (shade, rough, metal)]).save(goal, quality=93)
    return goal


def _surface(diffuse: Path | None, normal: Path | None, arm: Path | None, wide) -> dict:
    colour = _average(diffuse, True) if diffuse else np.full(3, 0.6)
    _, rough, metal = _average(arm, False) if arm else (1.0, 0.6, 0.0)
    where = {k: p.relative_to(ROOT).as_posix() for k, p in (("diffuse", diffuse), ("normal", normal), ("arm", arm)) if p}
    return {**where, "colour": _code(colour), "rough": round(float(rough), 3), "metal": round(float(metal), 3), "wide": [round(float(w), 3) for w in wide]}

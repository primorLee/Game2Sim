"""Fire that stands free, as on a candle, a torch or in a bowl, and what bursts: pictures of flames on sheets that cross each
other, so that it has a body from wherever one looks."""

from __future__ import annotations

import math
from functools import cache

import numpy as np

from haul.forms import normals_of, sheet
from haul.paint import paint
from haul.shapes import Model, Part, Skin, bounds, ellipsoid, moved, scaled
from haul.stuff import FIRES, THIN, photographs, real, scan

FULL, SHEETS = 0.62, 5  # so much of a picture's width is flames; sheets of each fire


def fire(high: float, wide: float | None = None, seed: int = 0, green: bool = False, glow: float = 1.0, at=(0.0, 0.0, 0.0)) -> Model:
    """Its foot is at `at`. Without a width it is as slim as the flame of a torch. A lamp (Glow) in it or behind it must be
    small, 0.018 m at most, or else its outline is seen through the flames as a white ring."""
    wide, kind = wide or 0.44 * high, "green_fire" if green else "wood_fire"
    if not photographs(f"{kind}_0"):
        return [Part(moved(ellipsoid((wide / 2.6, wide / 2.6, high / 2), rings=8, sides=12), np.add(at, (0, 0, high / 2))), paint("35d878" if green else "ff8a2a", glow=3.0, clear=0.4))]
    rng, model = np.random.default_rng([seed, 5]), []
    t, s = np.meshgrid(np.linspace(0, 1, 12), np.linspace(-1, 1, 9), indexing="ij")
    for k in range(SHEETS):
        a, b = rng.uniform(0, math.tau, 2)
        x = (0.40 / FULL * s + 0.07 * np.sin(4 * t + b) * t) * wide
        y = (0.20 * (0.6 - s**2) + 0.09 * np.sin(3.2 * t + a) * t) * wide  # no sheet is flat, so none is ever seen as a line
        yaw = k * math.pi / SHEETS + rng.uniform(-0.15, 0.15) + math.pi * rng.integers(0, 2)
        p = np.stack([x * math.cos(yaw) - y * math.sin(yaw), x * math.sin(yaw) + y * math.cos(yaw), high * (1.04 * t - 0.03)], axis=2) + at
        uv = np.stack([0.5 + 0.40 * s, 0.015 + 0.98 * t], axis=2)
        for way in (1, -1):  # a sheet shines only to the side it faces, so each has one to the other side right behind it
            out = way * normals_of(p)
            model.append(Part(sheet(p + 3e-4 * out, out, uv, back=way < 0), real(f"{kind}_{(seed + k) % FIRES}", glow=1.4 * glow / SHEETS / THIN, clear=0.5, lay="own")))
    return model


@cache
def _candle(high: float) -> tuple[Part, ...]:
    found = [part for part in scan("brass_candleholders", only="brass_candleholder_01") if "flame" in part.colour.stuff]
    if not found:
        return (Part(moved(ellipsoid((0.17 * high, 0.17 * high, high / 2), rings=6, sides=8), (0, 0, high / 2)), paint("ffc766", glow=7.0)),)
    low, top = bounds(found)
    model = []
    for mesh, colour in found:
        skin = scaled(moved(mesh, -(low + top) / 2 * (1, 1, 0) - low * (0, 0, 1)), high / (top[2] - low[2]))
        for way in (1, -1):
            model.append(Part(Skin(skin[0] + 1e-4 * way * skin.normals, skin[1][:, ::way], skin.uv, way * skin.normals), colour))
    return tuple(model)


def candle_flame(high: float = 0.036, at=(0.0, 0.0, 0.0)) -> Model:
    """That of a candle, as it was photographed, with its foot at `at`."""
    return [Part(moved(mesh, at), colour) for mesh, colour in _candle(high)]


def puffs(kind: str, count: int, far: float, size: float, seed: int = 0, glow: float = 0.0, colour: str | None = None, flat: float = 0.75) -> Model:
    """Hot gas or smoke around the origin: "fireball" or "smoke". Many small pictures of it, every way round, none of them
    further than `far` from there with its middle. It is `flat` times as far up and down as to the sides."""
    if not photographs(f"{kind}_0"):
        return [Part(ellipsoid((far + size / 3, far + size / 3, flat * far + size / 3), rings=8, sides=12), paint(colour or "ffb52e", glow=min(glow, 3.0), clear=0.5))]
    rng, found = np.random.default_rng([seed, count]), [[] for _ in range(FIRES)]
    t, s = np.meshgrid(np.linspace(-1, 1, 3), np.linspace(-1, 1, 3), indexing="ij")
    for i in range(count):
        way, a, b = rng.normal(size=3), rng.normal(size=3), rng.normal(size=3)
        a /= np.linalg.norm(a)
        b -= a * (a @ b)
        b /= np.linalg.norm(b)
        way *= rng.uniform(0, 1) ** (1 / 3) / np.linalg.norm(way)
        p = far * way * (1, 1, flat) + size / 2 * rng.uniform(0.75, 1.2) * (s[..., None] * a + t[..., None] * b)
        out = way + (0, 0, 0.35)  # it takes the light as the ball of all of them does
        out = np.broadcast_to(out / np.linalg.norm(out), p.shape)
        found[i % FIRES].append(sheet(p, out, np.stack([0.5 + 0.5 * s, 0.5 + 0.5 * t], axis=2)))
    return [Part(_together(some), real(f"{kind}_{k}", colour, glow=glow, clear=0.6, lay="own")) for k, some in enumerate(found) if some]


def _together(skins: list[Skin]) -> Skin:
    starts = np.cumsum([0, *(len(skin[0]) for skin in skins[:-1])])
    return Skin(np.vstack([skin[0] for skin in skins]), np.vstack([skin[1] + n for skin, n in zip(skins, starts)]), np.vstack([skin.uv for skin in skins]), np.vstack([skin.normals for skin in skins]))


# A blast from its middle, as it looks at one moment after the other: how many pictures of fire, how far out, how big and how
# bright, and the same of smoke with its colour
STAGES = (
    ((40, 0.16, 0.38, 7.0), None),
    ((70, 0.32, 0.48, 4.5), None),
    ((100, 0.46, 0.54, 2.8), (30, 0.58, 0.52, "2b221c")),
    ((100, 0.56, 0.58, 1.7), (70, 0.68, 0.62, "2b221c")),
    ((60, 0.56, 0.58, 0.8), (110, 0.74, 0.68, "352c26")),
    (None, (120, 0.82, 0.76, "453c35")),
    (None, (90, 0.92, 0.86, "544b44")),
    (None, (60, 1.02, 0.96, "5f5750")),
    (None, (34, 1.12, 1.04, "6a635d")),
)


def blast(k: int, seed: int = 0) -> Model:
    fire_, smoke = STAGES[k]
    return [*(puffs("fireball", *fire_[:3], seed, fire_[3]) if fire_ else []), *(puffs("smoke", *smoke[:3], seed + 1, 0.0, smoke[3]) if smoke else [])]

"""The sky and the sea, worked out anew for each moment of the day. Only the pictures need them, the trials do not.

The sky is painted by code and also gives the light: the same picture is what the water and the steel reflect.
The large waves are a mesh, and the small ones a normal map. Both move, and both become flat beside the raft,
so that the deck stays dry.
"""

import math
import struct

import numpy as np

from env.scene import SEA, TILE, at, turned
from env.surfaces import mix, noise, ramp

DAY = 480.0  # s, from the morning to the sunset
NEAR = 8.0  # m, half the side of the water around the raft, which has its own picture of foam
PATCH = 6.4  # m, the small waves repeat after this
GRAVITY = 9.81


# ---- the sky ----------------------------------------------------------------------------------------


def directions(n):
    """Where each pixel of the six sides of a cube looks, in the world."""
    s = (np.arange(n, dtype=np.float32) + 0.5) / n * 2 - 1
    a, b = np.meshgrid(s, s)
    one = np.ones_like(a)
    sides = [(one, a, -b), (-one, -a, -b), (a, -b, one), (a, b, -one), (a, -one, -b), (-a, one, -b)]  # +x -x up down -y +y
    d = np.stack([np.stack(side, -1) for side in sides])
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def _packed(rgb):
    """Three positive numbers in 32 bits, which is the format R11F_G11F_B10F."""
    half = np.clip(rgb, 0, 60000).astype(np.float16).view(np.uint16).astype(np.uint32)
    return ((half[..., 0] >> 4) | ((half[..., 1] >> 4) << 11) | ((half[..., 2] >> 5) << 22)).astype("<u4")


def ktx(levels, soft):
    """A file in the format KTX 1 with the six sides in several sizes. `soft` is the light for surfaces that do not shine."""
    text = b"sh\0" + "".join("%g %g %g\n" % tuple(row) for row in soft).encode() + b"\0"
    pair = struct.pack("<I", len(text)) + text + b"\0" * (-len(text) % 4)
    n = levels[0].shape[1]
    head = struct.pack("<13I", 0x04030201, 0x8C3A, 1, 0x1907, 0x8C3A, 0x8C3A, n, n, 0, 0, 6, len(levels), len(pair))
    return b"".join([b"\xabKTX 11\xbb\r\n\x1a\n", head, pair, *(struct.pack("<I", 4 * level.shape[1] ** 2) + _packed(level).tobytes() for level in levels)])


def _harmonics(d):
    """The first nine spherical harmonics, as the renderer wants them: with the cosine of the light already in them. It calls our z y, and our -y z."""
    x, y, z = d[..., 0], d[..., 2], -d[..., 1]
    return np.stack([0.282095 * np.ones_like(x), 0.488603 * y, 0.488603 * z, 0.488603 * x, 1.092548 * x * y, 1.092548 * y * z, 0.315392 * (3 * z * z - 1), 1.092548 * x * z, 0.546274 * (x * x - y * y)], -1)


class Sky:
    SIDE, LEVELS = 1024, (128, 64, 32, 16, 8)

    def __init__(self, plan):
        self.plan = plan
        full, small = directions(self.SIDE), directions(self.LEVELS[0])
        self.shape, self.seen = full.shape, full[..., 2] > -0.002
        self.full, self.small = (full[self.seen], *self._clouds(full[self.seen])), (small.reshape(-1, 3), *self._clouds(small.reshape(-1, 3)))
        # what a rough surface reflects is a blurred sky: one table of weights for each size
        self.blur, solid = {}, directions(32)
        coarse = solid.reshape(-1, 3)
        for k, n in enumerate(self.LEVELS[2:], 2):
            rough = 1 - math.sqrt(1 - k / (len(self.LEVELS) - 1))
            weights = np.clip(directions(n).reshape(-1, 3) @ coarse.T, 0, 1) ** (max(2 / rough**4 - 2, 0) / 4 + 1)
            self.blur[n] = (weights / weights.sum(1, keepdims=True)).astype(np.float32)
        area = (np.abs(solid).max(-1) ** 3).reshape(-1, 1)
        self.area, self.waves = area / area.sum() * 4 * math.pi, _harmonics(solid).reshape(-1, 9)

    def sun(self, seconds):
        """The direction to the sun, and the color of its light. It rises on the left, and sets behind the raft."""
        share = np.clip(seconds / DAY, 0, 1)
        high = math.radians(24 + 26 * math.sin(math.pi * min(share * 1.15, 1)) - 21.5 * ramp(share, 0.45, 1.0) ** 1.2)
        way = turned(self.plan, self.plan["bench"] * math.radians(200 - 118 * share))
        to = np.array([math.cos(way) * math.cos(high), math.sin(way) * math.cos(high), math.sin(high)])
        return to, np.exp(-np.array([0.045, 0.115, 0.27]) / (to[2] + 0.06))

    def _clouds(self, d):
        """How much cloud there is in each direction, how high in its cloud a place is, and the thin clouds far above, from 0 to 1."""
        n = 2048
        up, around, level = d[:, 2], np.arctan2(d[:, 1], d[:, 0]) / (2 * math.pi), np.arcsin(np.clip(d[:, 2], -1, 1))

        def look(picture, u, v):
            x, y = (u % 1) * n, (v % 1) * n
            i, j = x.astype(int), y.astype(int)
            fx, fy = x - i, y - j
            i, j, i1, j1 = i % n, j % n, (i + 1) % n, (j + 1) % n
            return (picture[j, i] * (1 - fx) + picture[j, i1] * fx) * (1 - fy) + (picture[j1, i] * (1 - fx) + picture[j1, i1] * fx) * fy

        # heaps of cloud that stand on a flat base a little above the horizon
        heap = look(0.72 * noise(n, n, 1.85, 71) + 0.28 * noise(n, n, 1.45, 72), around * 2.0, level * 1.15)
        broad = look(noise(n, n, 1.9, 75), around, level * 0.05 + 0.3)
        base, top = 0.050, 0.10 + 0.30 * ramp(broad, 0.35, 0.95)
        share = (level - base) / (top - base)
        heaps = ramp(heap + 0.25 * broad - 0.42 * np.clip(share, 0, 3) - 0.10, 0.18, 0.40) * ramp(level, base - 0.010, base + 0.016)
        heaps = heaps * heaps * (3 - 2 * heaps)
        tall = np.clip(0.25 + 0.75 * share + 0.9 * (heap - 0.55), 0, 1)
        flat = np.maximum(up, 0.02) + 0.12
        thin = ramp(look(noise(n, n, 1.7, 73, stretch=(1.0, 0.35)), d[:, 0] / flat * 0.16, d[:, 1] / flat * 0.16), 0.52, 0.95) * ramp(up, 0.10, 0.35) * 0.55
        return [a.astype(np.float32)[:, None] for a in (heaps, tall, thin)]

    def paint(self, view, seconds, light=False):
        """The light from every direction of a view. `light` leaves out the disc of the sun, which is a light of its own."""
        d, heaps, tall, thin = view
        if light:  # ripples blur the clouds that they mirror
            heaps, thin = heaps * np.float32(0.45), thin * np.float32(0.45)
        to, warm = self.sun(seconds)
        color = lambda *c: np.array(c, np.float32)
        to, warm = to.astype(np.float32), warm.astype(np.float32)
        low, day = np.float32(ramp(math.degrees(math.asin(to[2])), 24, 3)), np.float32(0.34 + 0.66 * ramp(to[2], 0.0, 0.35))  # `low` is 1 at the sunset
        near = np.clip(d @ to, 0, 1)[:, None]
        side, glow = near * near, np.exp(np.float32(64) * (near - 1))
        zenith = mix(color(0.085, 0.235, 0.60), color(0.10, 0.16, 0.36), low)
        rim, away = mix(color(0.52, 0.70, 0.86), color(0.98, 0.56, 0.33), low * np.float32(0.85)), mix(color(0.47, 0.66, 0.85), color(0.52, 0.45, 0.55), low)
        edge, fall = away * (1 - side) + rim * side, np.exp(np.maximum(d[:, 2:], 0) * np.float32(-4.2))
        sky = (zenith * (1 - fall) + edge * fall) * day + warm * ((0.20 * side**4 + 0.55 * glow + 1.2 * glow**9) * (np.float32(0.55) + np.float32(0.6) * low))
        lit = warm * (np.float32(0.95) + np.float32(1.1) * side**3) * (np.float32(0.9) - np.float32(0.1) * low) + np.float32(0.18) * zenith
        shade = mix(color(0.46, 0.55, 0.68), color(0.42, 0.33, 0.40), low) * (day * np.float32(0.95))
        haze = np.float32(0.35) * fall
        puff = (shade * (1 - tall) + lit * tall) * (1 - haze) + edge * (day * haze)
        sky = sky * (1 - thin) + (np.float32(0.75) * lit + np.float32(0.25) * sky) * thin
        sky = sky * (1 - heaps * np.float32(0.94)) + puff * heaps * np.float32(0.94)
        deep = self.deep(seconds).astype(np.float32)
        if light:  # a wave that looks down mirrors another wave, and that one the sky. Close to the horizon, waves hide a part of it
            sky = sky * (1 - np.float32(0.25) * np.exp(-np.abs(d[:, 2:]) * 6))
            under = np.clip(-d[:, 2:] / np.float32(0.55), 0, 1) ** np.float32(0.6)
        else:
            sky = sky + warm * 60 * np.clip((near - np.float32(0.99991)) * 16000, 0, 1)
            under = (d[:, 2:] < 0).astype(np.float32)
        return sky * (1 - under) + deep * under

    def deep(self, seconds):
        """The light that comes out of deep water."""
        to, _ = self.sun(seconds)
        return np.array([0.008, 0.085, 0.120]) * float(0.12 + 0.88 * ramp(to[2], 0.0, 0.40))

    def files(self, seconds):
        """The sky that is seen, and the light that it gives, each as a KTX file."""
        full = np.empty((*self.shape[:3], 3), np.float32)
        full[:] = self.deep(seconds)
        full[self.seen] = self.paint(self.full, seconds)
        plain = lambda a, n: a.reshape(6, n, a.shape[1] // n, n, a.shape[1] // n, 3).mean((2, 4))
        n = self.LEVELS[0]
        levels = [self.paint(self.small, seconds, light=True).reshape(6, n, n, 3)]
        levels.append(plain(levels[0], self.LEVELS[1]))
        flat = plain(levels[0], 32).reshape(-1, 3)
        levels += [(self.blur[n] @ flat).reshape(6, n, n, 3) for n in self.LEVELS[2:]]
        soft = self.waves.T @ (flat * self.area)
        soft = soft * (np.array([1, 2 / 3, 2 / 3, 2 / 3, 0.25, 0.25, 0.25, 0.25, 0.25]) * np.array([0.282095, *[0.488603] * 3, 1.092548, 1.092548, 0.315392, 1.092548, 0.546274]))[:, None]
        return ktx([full], soft), ktx(levels, soft)


# ---- the waves --------------------------------------------------------------------------------------


class Waves:
    """The height of the sea at every place and moment."""

    def __init__(self, plan, seed=5):
        rng = np.random.default_rng(seed)
        self.plan, wind = plan, turned(plan, plan["bench"] * 2.5)
        long = np.geomspace(1.1, 34.0, 26) * rng.uniform(0.93, 1.07, 26)
        way = wind + rng.normal(0, 0.55, 26)
        k = 2 * math.pi / long
        self.k, self.speed, self.start = np.column_stack([k * np.cos(way), k * np.sin(way)]), np.sqrt(GRAVITY * k), rng.uniform(0, 2 * math.pi, 26)
        self.high = 0.0115 * long**0.62
        # the small waves, from 3 cm to 3 m
        n = 512
        f = np.fft.fftfreq(n, 1 / n) * 2 * math.pi / PATCH
        kx, ky = np.meshgrid(f, f)
        size = np.hypot(kx, ky)
        size[0, 0] = 1
        along = (kx * math.cos(wind) + ky * math.sin(wind)) / size
        power = size**-3.35 * (0.18 + along**2) * (along > -0.3) * (size > 2 * math.pi / 3.0) * np.exp(-((size * 0.0045) ** 2))
        self.start_small = (rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n))) * np.sqrt(power)
        self.start_small[0, 0] = 0
        self.kx, self.ky, self.speed_small = kx, ky, np.sqrt(GRAVITY * size + 7.4e-5 * size**3)
        scale = np.std(self._slopes(0.0))
        self.start_small *= 0.085 / scale

    def calm(self, x, y):
        """From 0.1 beside the raft to 1 in the open sea."""
        edge = np.maximum(np.abs(x), np.abs(y)) - TILE
        t = ramp(edge, 0.2, 9.0)
        return 0.10 + 0.90 * t * t * (3 - 2 * t)

    def _slopes(self, seconds):
        h = self.start_small * np.exp(-1j * self.speed_small * seconds)
        both = np.fft.ifft2((1j * self.kx - self.ky) * h)  # the slope along x is the real part of one picture, and along y of another, so they share one transform
        other = np.fft.ifft2((1j * self.kx + self.ky) * h)
        return np.stack([(both.real + other.real) / 2, (other.imag - both.imag) / 2], -1).astype(np.float32)

    def small(self, seconds):
        """The slopes of the small waves on one patch of the sea."""
        return self._slopes(seconds)

    def large(self, x, y, seconds):
        """Height and slopes of the large waves."""
        x, y = np.asarray(x, np.float32), np.asarray(y, np.float32)
        high, sx, sy = (np.zeros_like(x) for _ in range(3))
        for (kx, ky), speed, start, tall in zip(self.k, self.speed, self.start, self.high):
            phase = np.float32(kx) * x + np.float32(ky) * y + np.float32((start - speed * seconds) % (2 * math.pi))
            slope = np.float32(tall) * np.cos(phase)
            high += np.float32(tall) * np.sin(phase)
            sx += np.float32(kx) * slope
            sy += np.float32(ky) * slope
        calm = self.calm(x, y).astype(np.float32)
        return SEA + calm * high, calm * sx, calm * sy


def upright(n):
    """The quaternions that turn z to each of these directions, as the renderer wants them."""
    q = np.column_stack([-n[:, 1], n[:, 0], np.zeros(len(n), n.dtype), 1 + n[:, 2]])
    q[n[:, 2] < -0.9999] = (1, 0, 0, 0)
    return (q / np.linalg.norm(q, axis=1, keepdims=True)).astype(np.float32)


def around():
    """A round net over the whole sea, fine at the raft and coarse at the horizon, without the square in the middle."""
    n = 560
    turn = np.arange(n) * 2 * math.pi / n
    square = NEAR / np.maximum(np.abs(np.cos(turn)), np.abs(np.sin(turn)))
    rings = [square]
    far = np.geomspace(NEAR * 1.45, 6000, 190)
    for step in np.linspace(0, 1, 42)[1:-1]:
        rings.append(square * (1 - step) + far[0] * step)
    rings += [np.full(n, r) for r in far]
    r = np.array(rings)
    x, y = (r * np.cos(turn)).ravel(), (r * np.sin(turn)).ravel()
    a = np.arange((len(r) - 1) * n).reshape(-1, n)
    b = np.roll(a, -1, 1)
    return x, y, np.stack([a, a + n, b + n, a, b + n, b], -1).reshape(-1, 3)


def middle(n=300):
    """The square net around the raft."""
    s = np.linspace(-NEAR, NEAR, n + 1)
    x, y = (a.ravel() for a in np.meshgrid(s, s))
    a = np.arange(n * (n + 1)).reshape(n, n + 1)[:, :-1]
    return x, y, np.stack([a, a + 1, a + n + 2, a, a + n + 2, a + n + 1], -1).reshape(-1, 3)

"""A bed of coals, moving tongues of flame and embers. Only the light is coupled."""

import math

import numpy as np

from .mesh import TAU, grid, rot, unit


def fire_colors():
    """A cyclic emissive color ramp wrapped around the curved plume surfaces."""
    u, v = np.meshgrid(np.linspace(0, TAU, 128), np.linspace(0, 1, 256))
    noise = (
        0.156 * np.sin(3 * u + 9 * v + np.sin(8 * v + u))
        + 0.047 * np.sin(7 * u - 17 * v + 0.2 * np.sin(4 * u))
        + 0.041 * np.sin(9 * u + 13 * v + 4 * np.sin(7 * v))
    )
    heat = np.clip((1 - v) * 1.18 + noise - 0.035 * np.cos(28 * v - 3 * u), 0, 1)
    x = [0, 0.16, 0.4, 0.63, 0.78, 1]
    rgb = np.stack(
        [
            np.interp(heat, x, p)
            for p in (
                [129, 231, 253, 255, 255, 255],
                [12, 50, 93, 159, 209, 251],
                [0, 1, 7, 13, 31, 131],
            )
        ],
        axis=-1,
    )
    return np.ascontiguousarray(rgb, dtype=np.uint8)


class Plumes:
    """Tapered, rising 3-D surfaces. One batched mesh upload per clock tick."""

    def __init__(self, source, par):
        self.source = source
        self.par = par
        self.axial, self.ring = 23, 11
        a, n = self.axial, self.ring
        self.u, self.z = np.meshgrid(np.linspace(0, TAU, n), np.linspace(0, 1, a))
        self.cx, self.cy = np.cos(self.u), np.sin(self.u)
        self.f = (grid(a, n)[None] + np.arange(len(par))[:, None, None] * n * a).reshape(-1, 3)
        self.p, self.w, self.h, self.rate, self.bias = np.array(par).T[:, :, None, None]

    def mesh(self, t, level):
        p, w, h, rate, b = self.p, self.w, self.h, self.rate, self.bias
        z, u = self.z, self.u
        time = t * rate
        live = (
            0.71
            + 0.215 * np.sin(9 * time + p)
            + 0.13 * np.sin(17 * time - 2.45 * p)
            + 0.07 * np.cos(24 * time - 2 * p)
        )
        high = level * h * live
        wave = 7.6 * z - 14.2 * time + p
        flick = (
            1
            + 0.40 * np.sin(wave)
            + 0.31 * np.sin(17.6 * z - 18 * time + 0.4 * p)
            + 0.1 * np.cos(u * 3 + 6 * z + p)
        )
        r = w * (1 - z) ** 0.91 * (0.9 + 0.14 * np.sin(z * 7.2)) * flick + 0.00003
        end = 0.53 * np.sin(6 * time + p) + 0.45 * np.cos(2 * p - 5 * time)
        bend = z**1.2 * h
        x = self.source[:, 0, None, None] + bend * (
            b + 0.102 * np.sin(wave) + 0.115 * end + 0.026 * np.sin(19 * z - 17 * time - p)
        )
        y = self.source[:, 1, None, None] + bend * (
            0.047 * np.cos(wave * 0.88 + p) + 0.066 * np.sin(3 * time + p)
        )
        zz = self.source[:, 2, None, None] + high * z + 0.18 * r * np.sin(u + p + 2 * t)
        vertices = np.stack([x + r * self.cx, y + 0.88 * r * self.cy, zz], axis=-1)
        normals = np.stack(
            (
                np.broadcast_to(self.cx, r.shape),
                np.broadcast_to(self.cy, r.shape),
                0.17 + 0.18 * np.sin(1.17 * wave + u),
            ),
            axis=-1,
        )
        uv = np.stack([u / TAU + p / TAU - 0.34 * time, 0.02 + 0.95 * z + 0 * u + 0 * p], axis=-1)
        return (
            vertices.reshape(-1, 3),
            unit(normals.reshape(-1, 3)),
            uv.reshape(-1, 2),
            self.f,
        )


class Coals:
    """Dynamic light, geometry and sparks. No visual flag supplies reward."""

    def __init__(self, art, x, y, z, width, depth, *, seed=6, size=1.0, count=18):
        rng = np.random.default_rng(seed)
        art.finish("ember", "fc4710", 0.15, 0.6, glow=0.025)
        art.finish("orange", "ff5211", 0.12, 0.57, glow=0.072)
        art.finish("fizzle", "ffce54", glow=0.53)
        art.finish("plume", "fffbed", rough=1.0, texture="flame", repeat=1.0, glow=0.245)
        art.box("ember", (x, y, z), (width, depth, 0.006), 0.002)
        for i in range(61):
            u = x + width * rng.uniform(-0.47, 0.47)
            v = y + depth * rng.uniform(-0.45, 0.45)
            h = z + rng.uniform(0.001, 0.009) * size
            shape = rng.uniform(0.014, 0.036, 3) * size
            art.stone(
                ("soot", "iron", "orange", "shadow", "soot")[i % 5],
                (u, v, h),
                shape,
                i + 91,
                n=6,
            )
        self.sparks = {}
        source = []
        par = []
        for i in range(count):
            u = x + width * rng.uniform(-0.42, 0.42)
            v = y + depth * rng.uniform(-0.25, 0.31)
            height = z + 0.007 * size
            w = size * rng.uniform(0.005, 0.022)
            high = size * rng.uniform(0.057, 0.132)
            phase = rng.uniform(0, TAU)
            art.frame = "@spark" + str(i)
            self.sparks[art.frame] = ((u, v, height), phase, 0.10 + rng.random() * 0.099)
            art.cyl("fizzle", (0, 0, 0), size * 0.00048, size * 0.0029, n=5)
            source.append((u, v, height))
            par.append((phase, w, high, rng.uniform(0.68, 1.22), -0.87 * (u - x)))
        art.frame = "@plumes"
        self.plume = Plumes(np.array(source), par)
        art.add("plume", self.plume.mesh(0, 1))
        self.last = None
        art.frame = "world"

    def animate(self, camera, t, level=1.0):
        if self.last != (t, level):
            obj, mesh, cfg = camera.geometry["@plumes", "plume"]
            if level:
                camera.update_mesh(mesh, cfg, *self.plume.mesh(t, level))
            obj.set_pose([0, 0, 0 if level else -5.0], np.eye(3).ravel())
            for obj, name, mat in camera.dynamic:
                if name not in self.sparks:
                    continue
                (x, y, z), p, h = self.sparks[name]
                u = (t * (1.09 + h) + p) % 1
                x += 0.013 * math.sin(8 * t + p) + 0.034 * u
                z = (
                    z + u * h
                    if u < 0.82 and level and (u < 0.44 or math.sin(p * 15) > 0.1)
                    else -5.0
                )
                obj.set_pose((x, y, z), rot(y=0.32 * math.sin(p + 8 * t)).ravel())
            self.last = t, level
        return level * (
            0.94
            + 0.055 * math.sin(8 * t)
            + 0.075 * math.sin(16 * t + 1.1)
            + 0.026 * math.sin(24.2 * t)
        )

"""Independent targets for the two actors on one clock. All distances in metres."""

from math import ceil, sqrt
import numpy as np
from .model import ik, PX, PZ, SPEED, DEX3
from . import model


def blend(x):
    return x * x * x * (10 + x * (-15 + 6 * x))


def angle(w):
    if not 0 <= w <= 0.08:
        raise ValueError("width")
    return model.tool.targets(w) if DEX3 else (w / 2, w / 2)


class Pair:
    def __init__(self, w, tick, log):
        self._w = w
        self._tick = tick
        self._log = log
        self._xyz = None
        self.dt = w.dt
        self.ids = w.ids

    def look(self):
        return self._w.observation()

    def _array(self, x, n=0):
        a = np.asarray(x, dtype=float)
        if a.shape == ():
            a = np.full(len(self.ids), float(a))
        if (
            a.shape != ((len(self.ids), n) if n else (len(self.ids),))
            or not np.isfinite(a).all()
        ):
            raise ValueError("one target per robot")
        return a

    def _run(self):
        self._tick(self._w.nom)

    def wait(self, seconds):
        if not 0.001 <= seconds <= 90:
            raise ValueError("wait")
        self._log("wait", seconds=float(seconds))
        for _ in range(ceil(seconds / self.dt)):
            self._run()

    def grip(self, opening, force=8.0, seconds=0.48):
        end = np.array([angle(v) for v in self._array(opening)])
        self._fingers(end, force, seconds)

    def fingers(self, angles, force=8.0, seconds=0.48):
        if not DEX3:
            raise ValueError("requires Dex3")
        self._fingers(
            np.array([model.tool.check(v) for v in self._array(angles, 7)]),
            force,
            seconds,
        )

    def _fingers(self, target, force, seconds):
        if not 0.08 <= seconds <= 4:
            raise ValueError("finger time")
        w = self._w
        w.force(self._array(force))
        old = w.jaw.copy()
        self._log(
            "fingers", target=target.tolist(), force=w.effort.tolist(), seconds=seconds
        )
        n = ceil(seconds / self.dt)
        for k in range(1, n + 1):
            w.jaw = old + blend(min(1.0, k / (n * 0.82))) * (target - old)
            self._run()

    def move(self, points, seconds):
        end = self._array(points, 3)
        if not 0.05 <= seconds <= 8:
            raise ValueError("arm time")
        w = self._w
        target = np.array([ik(v) for v in end])
        start = w.nom.copy()

        def q(u):
            if self._xyz is None:
                return start + (target - start) * blend(u)
            return np.array([ik(v) for v in self._xyz + (end - self._xyz) * blend(u)])

        vmax = 40 * np.abs(np.diff([q(k / 40) for k in range(41)], axis=0)).max(
            axis=(0, 1)
        )
        if np.any(vmax > np.array(SPEED) * seconds * 0.998):
            raise ValueError(("too fast", vmax, seconds))
        self._log("move", xyz=end.tolist(), seconds=float(seconds))
        n = ceil(seconds / self.dt)
        for k in range(1, n + 1):
            self._tick(q(k / n))
        self._xyz = end.copy()

    def wheels(self, velocity, seconds, accel=0.38):
        """Independent signed rolling speeds in m/s. Let go by commanding zero."""
        target = self._array(velocity)
        if (
            max(abs(target)) > 0.62
            or not self.dt <= seconds <= 30
            or not 0.1 <= accel <= 1.30
        ):
            raise ValueError("wheel target")
        w = self._w
        self._log("wheels", velocity=target.tolist(), seconds=seconds, accel=accel)
        for _ in range(ceil(seconds / self.dt)):
            w.speed += np.clip(target - w.speed, -accel * self.dt, accel * self.dt)
            self._run()

    def drive(self, y, speed=0.19, accel=0.38, shape=0.50):
        """Wheel motors commanded using just base encoders. Smooth cruise with active braking."""
        if not 0 <= shape <= 0.8:
            raise ValueError("pulse spacing")
        target = self._array(y)
        if (
            max(abs(target)) > 5.0
            or not 0.025 <= speed <= 0.62
            or not 0.1 <= accel <= 1.30
        ):
            raise ValueError("drive")
        w = self._w
        self._log("drive", y=target.tolist(), speed=speed, accel=accel, shape=shape)
        origin = w.bodies[:, w.base, 1].copy()
        dist = target - origin
        longest = float(max(abs(dist)))
        if longest < 0.00015:
            self._run()
            return
        v = min(speed, sqrt(longest * accel / 1.50))
        rise = v * 1.50 / accel
        cruise = max(0.0, longest / v - rise)
        end = 2 * rise + cruise

        def accel_shape(t):
            u = t / rise
            return v * rise * u**3 * (1.0 - 0.5 * u), v * u * u * (3.0 - 2 * u)

        def sample(t):
            if t <= 0:
                return 0.0, 0.0
            if t < rise:
                return accel_shape(t)
            if t < rise + cruise:
                return v * (t - 0.5 * rise), v
            if t < end:
                a, r = accel_shape(end - t)
                return longest - a, r
            return longest, 0.0

        # Three positive impulses, spaced at half the nominal period of a 245 mm line.
        # Applying them to wheel references keeps the load entirely passive.
        for k in range(1, ceil((end + 2 * shape + 0.52) / self.dt) + 1):
            t = k * self.dt
            d0, r0 = sample(t)
            d1, r1 = sample(t - shape)
            d2, r2 = sample(t - 2 * shape)
            d, r = (d0 + 2 * d1 + d2) * 0.25, (r0 + 2 * r1 + r2) * 0.25
            goal = origin + dist * d / longest
            err = goal - w.bodies[:, w.base, 1]
            cmd = np.clip(dist * r / longest + 4 * err, -speed, speed)
            w.speed += np.clip(cmd - w.speed, -accel * self.dt, accel * self.dt)
            self._run()
        for _ in range(ceil(speed / accel / self.dt) + 1):
            if max(abs(w.speed)) < 1e-10:
                break
            w.speed += np.clip(-w.speed, -accel * self.dt, accel * self.dt)
            self._run()

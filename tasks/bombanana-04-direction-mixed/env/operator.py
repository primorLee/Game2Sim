"""Operator skills. No simulation instance, seed, fixture, or answer table is an input."""

from dataclasses import dataclass
from typing import Callable

import numpy as np

from .registration import POSE, LostTab, correction, sense

# Calibrated metric layout of a six-dot cell. Visit neighbours in a snake path.
TOUR = (0, 1, 2, 5, 4, 3)
DOTS = tuple((0.14 + (-0.006 if k < 3 else 0.006), 0.012 - (k % 3) * 0.012) for k in range(6))
NUMBER = {1: 1, 3: 2, 9: 3, 25: 4, 17: 5, 11: 6, 27: 7, 19: 8, 10: 9}


@dataclass(frozen=True)
class Port:
    move: Callable
    hold: Callable
    wrist: Callable
    new_frame: Callable
    force: Callable
    progress: Callable
    describe: Callable
    note: Callable


def digit(bits):
    if len(bits) != 6 or any(bit not in (0, 1) for bit in bits):
        return None
    return NUMBER.get(sum(b << i for i, b in enumerate(bits)))


def tactile_vote(values):
    # Recheck weak responses.
    force = float(np.median(values))
    if force < 0.055:
        return 0
    if force >= 0.32:
        return 1
    return None


class Operator:
    def __init__(self, io):
        self.io = io
        self.dot = -1
        self.bits = [-1] * 6
        self.aligned = False
        self.registrations = []
        self.offset = np.zeros(2)
        self.touch_enabled = True
        self.align_enabled = True
        self.adapt = True
        self.extra_stroke = False
        self.pressure_control = True
        self.pressing = ""
        self.phase = ""

    def align(self):
        if self.aligned:
            return
        io = self.io
        io.describe("Locate the closed case")
        io.move(POSE, 0.76)
        io.hold(0.15)
        correction_m = np.zeros(2)
        for k in range(3):
            fine = bool(k)
            d, score = sense(io.wrist(), fine)
            raw = correction(d, fine)
            self.registrations.append(
                dict(
                    delta_px=d.tolist(),
                    delta_mm=raw.tolist(),
                    score=score,
                    applied_m=correction_m.tolist(),
                )
            )
            io.note("edge_view", sample=k, scale="rim" if k else "handle")
            if k and np.linalg.norm(raw) < 0.75:
                break
            if k == 2:
                raise LostTab("registration did not converge")
            correction_m += np.round(raw) / 1000.0
            if np.linalg.norm(correction_m) > 0.025:
                raise LostTab("unsafe correction")
            io.describe("Centre the wrist by the rim")
            if self.align_enabled:
                io.move(POSE + np.r_[correction_m, 0.0], 0.25)
            else:
                io.hold(0.25)
            io.hold(0.13)
            if not self.align_enabled:
                self.aligned = True
                io.note("registration_skipped")
                return
        self.offset = correction_m
        io.new_frame(correction_m)
        io.note("registered", samples=len(self.registrations))
        self.aligned = True

    def read(self):
        io = self.io
        self.bits = [-1] * 6
        self.phase = "scan"
        io.describe("Approach the tactile cell")
        io.move((0.14, 0.0, 0.156), 0.66)
        io.move((*DOTS[0], 0.091), 0.31)
        for j, k in enumerate(TOUR):
            self.dot = k
            io.describe("Feel dot " + str(k + 1))
            if j:
                io.move((*DOTS[k], 0.091), 0.13)
            value = None
            for depth in (0.080, 0.0795):
                io.move((*DOTS[k], depth), 0.125)
                io.hold(0.072)
                samples = []
                for _ in range(5):
                    io.hold(0.01)
                    samples.append(io.force() if self.touch_enabled else 0.0)
                value = tactile_vote(samples)
                if value is not None:
                    break
            self.bits[k] = -1 if value is None else value
            io.note("touch_bit", dot=k, bit=self.bits[k], sample_count=5)
            io.move((*DOTS[k], 0.091), 0.125)
        self.dot = -1
        result = digit(self.bits)
        io.note("touch_read", value=result)
        self.phase = ""
        io.describe("Withdraw the probe")
        io.move((*DOTS[TOUR[-1]], 0.152), 0.26)
        return result

    def press(self, point, direction):
        io = self.io
        self.pressing = direction
        self.phase = "approach"
        io.describe("Direction / " + direction)
        before = io.progress()
        io.move((*point, 0.16), 0.6)
        io.move((*point, 0.102), 0.31)
        io.hold(0.05)
        self.phase = "press"
        z = 0.102
        # The nominal stroke ends at a commanded probe height of 87 mm.
        target = 0.0915 if self.extra_stroke else 0.095
        while z > target + 1.0e-7:
            gentle = self.adapt and self.pressure_control and io.force() > 1.0
            z = max(target, z - (0.00025 if gentle else 0.00050))
            io.move((*point, z), 0.03 if gentle else 0.02)
            if self.adapt and (
                io.progress() != before or (self.pressure_control and io.force() > 3.0)
            ):
                break
        io.hold(0.065)
        if io.progress() == before:
            io.note("short_stroke", axis=direction)
            if self.adapt:
                self.phase = "deepen"
                io.describe("Extend after a short stroke")
                # Slow down as pressure increases. One bounded attempt.
                for _ in range(14):
                    f = io.force() if self.pressure_control else 0.0
                    if f >= 3.0 or io.progress() != before or z <= 0.0915:
                        break
                    step = (
                        0.00050
                        if not self.pressure_control
                        else 0.00065
                        if f < 0.28
                        else 0.00045
                        if f < 1.10
                        else 0.00025
                    )
                    z = max(0.0915, z - step)
                    io.move((*point, z), 0.035)
                    io.hold(0.02)
                if io.progress()[1] > before[1]:
                    io.note("press_recovered", axis=direction)
        if io.progress() == before:
            io.note("press_not_registered", axis=direction)
        self.phase = "release"
        io.move((*point, 0.164), 0.30)
        io.hold(0.085)
        self.phase = ""
        self.pressing = ""

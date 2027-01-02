"""Mechanical realization of the six-dot cell. Only the plant sees the fitted dimensions."""

from dataclasses import asdict, dataclass
from random import Random
from xml.etree import ElementTree as ET

import numpy as np

# Plate addressing is column major. These are the existing glyphs.
CODES = (0, 1, 3, 9, 25, 17, 11, 27, 19, 10)
PITCH = 0.012
TIP_LENGTH = 0.008
MAX_RISE = 0.0068


def locations():
    return tuple((0.14 + (-0.006 if k < 3 else 0.006), 0.012 - (k % 3) * PITCH) for k in range(6))


@dataclass(frozen=True)
class Fit:
    x: float
    y: float
    depth: tuple
    springs: tuple
    friction: tuple
    pins: tuple

    def meta(self):
        d = asdict(self)
        return {k: list(v) if isinstance(v, tuple) else v for k, v in d.items()}


def fit(seed, profile="shifted"):
    """Mechanical sensitivity test, independent of the page and puzzle draws."""
    if profile == "nominal":
        return Fit(0.0, 0.0, (0.0,) * 4, (380.0,) * 4, (0.38,) * 4, (480.0,) * 6)
    if profile not in ("shifted", "xy", "keys", "refit"):
        raise ValueError(profile)
    rng = Random(f"field-tool/calibration/{int(seed)}")

    def signed(lo, hi):
        return rng.choice([-1, 1]) * rng.randint(int(lo), int(hi)) / 1000.0

    x, y = signed(5.0, 14.0), signed(4.0, 11.0)
    depth = tuple(round(rng.uniform(0.0, 0.00525), 6) for _ in range(4))
    springs = tuple(round(rng.uniform(320.0, 520.0), 2) for _ in range(4))
    friction = tuple(round(rng.uniform(0.32, 0.75), 3) for _ in range(4))
    pins = tuple(round(rng.uniform(390, 600), 1) for _ in range(6))
    if profile == "refit":
        # The paired experiment changes only the operator mount. The sub-mm
        # displacement is not on the millimetre commissioning grid.
        x = -x + rng.choice([-0.00019, 0.00019])
        y = -y + rng.choice([-0.00017, 0.00017])
    if profile == "xy":
        return Fit(x, y, (0.0,) * 4, (380.0,) * 4, (0.38,) * 4, (480.0,) * 6)
    if profile == "keys":
        return Fit(0.0, 0.0, depth, springs, (0.38,) * 4, (480.0,) * 6)
    return Fit(x, y, depth, springs, friction, pins)


def dots(hardware):
    bodies = []
    act = []
    for k, (x, y) in enumerate(locations()):
        # A real guide bore made of eight faces leaves a 0.4 mm radial
        # bearing clearance for the plunger. Only the flush LED is paint.
        for i in range(8):
            a = np.pi * i / 4
            bx, by = x + 0.00445 * np.cos(a), y + 0.00445 * np.sin(a)
            bodies.append(
                f'<geom type="box" name="rim{k}_{i}" pos="{bx} {by} .065" '
                f'euler="0 0 {a}" size=".00065 .00189 .0027" material="van_steel"/>'
            )
        bodies.append(f"""
        <body name="plunger{k}" pos="{x} {y} .0662" gravcomp="1">
          <joint name="dot_stroke{k}" type="slide" axis="0 0 1" range="0 .0072" damping="1.4" armature=".003"/>
          <geom name="pin{k}" type="cylinder" size=".0034 .00185" mass=".004" material="van_brass" solref=".005 1" friction=".25 .001 .0001"/>
          <geom name="braille{k}" type="cylinder" size=".0027 .00010" pos="0 0 .00186" material="led" rgba=".55 .55 .55 1" contype="0" conaffinity="0" mass="0"/>
          <geom name="stem{k}" type="cylinder" size=".0025 .005" pos="0 0 -.0068" material="van_steel" mass=".002"/>
        </body>""")
        act.append(
            f'<position name="dot_motor{k}" joint="dot_stroke{k}" kp="{hardware.pins[k]}" kv="2.3" ctrlrange="0 {MAX_RISE}" forcerange="-4 4"/>'
        )
    # The steel cartridge and its ribs bridge the spaces between bores.
    for i, (cx, cy, sx, sy) in enumerate(
        [
            (0, 0, 0.00084, 0.022),
            (-0.014, 0, 0.004, 0.022),
            (0.014, 0, 0.004, 0.022),
            (0, 0.006, 0.011, 0.00084),
            (0, -0.006, 0.011, 0.00084),
            (0, 0.0195, 0.011, 0.0025),
            (0, -0.0195, 0.011, 0.0025),
        ]
    ):
        bodies.append(
            f'<geom name="cartridge{i}" type="box" pos="{0.14 + cx} {cy} .0647" '
            f'size="{sx} {sy} .0022" material="van_shadow"/>'
        )
    return "".join(bodies), "".join(act)


def attach(wrist, point):
    """Rigid sensing adapter attached to the closed jaws, not a carried body."""

    def pos(offset):
        return " ".join(str(round(float(n), 7)) for n in point + np.array([0.0, 0.0, offset]))

    ET.SubElement(
        wrist,
        "geom",
        name="probe_ferrule",
        type="cylinder",
        size=".0042 .0016",
        pos=pos(0.00095),
        material="van_brass",
        mass=".001",
        contype="2",
        conaffinity="13",
    )
    ET.SubElement(
        wrist,
        "geom",
        name="A_probe",
        type="capsule",
        size=".0025 .00215",
        pos=pos(0.00335),
        mass=".0015",
        rgba=".08 .21 .27 1",
        solref=".005 1",
        solimp=".94 .986 .001",
        priority="1",
        friction=".5 .001 .0002",
        contype="2",
        conaffinity="13",
    )
    ET.SubElement(
        wrist,
        "site",
        name="probe_patch",
        type="capsule",
        size=".00295 .00255",
        pos=pos(0.00335),
        rgba="0 0 0 0",
    )
    return '<touch name="probe_N" site="probe_patch"/>'


class Circuit:
    """Refresh the physical output at cue changes. No answers enter a policy."""

    def __init__(self, m, d):
        self.ids = [m.actuator(f"dot_motor{i}").id for i in range(6)]
        self.d = d

    def show(self, game):
        n = 0 if game.direction == 4 else game.layout["clues"][game.direction][0]
        self.d.ctrl[self.ids] = [MAX_RISE if CODES[n] & (1 << k) else 0.0 for k in range(6)]

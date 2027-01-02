"""Passive rail and rotary control. Only finger contact can engage a control."""

import math
import xml.etree.ElementTree as ET

from env.arm import box, vec

SLIDE = (0.623, -0.161)
PIVOT = (0.602, 0.088)
RADIUS = 0.048
STROKE = 0.064
TURN = 1.24


def install(world):
    x, y = SLIDE
    box(world, "guide", (x - 0.032, y, 0.007), (0.063, 0.028, 0.007), color=(0.19, 0.26, 0.28))
    slide = ET.SubElement(world, "body", name="shuttle", pos=vec([x, y, 0.015]))
    ET.SubElement(
        slide,
        "joint",
        name="travel",
        type="slide",
        axis="-1 0 0",
        range=vec([0, STROKE]),
        damping="2",
        frictionloss=".45",
    )
    box(slide, "runner", (0, 0, 0.005), (0.02, 0.019, 0.005), 0.035, (0.52, 0.59, 0.62))
    box(slide, "pull", (0, 0, 0.032), (0.015, 0.016, 0.022), 0.025, (0.09, 0.47, 0.5))
    x, y = PIVOT
    ET.SubElement(
        world,
        "geom",
        name="dial_plate",
        type="cylinder",
        pos=vec([x, y, 0.007]),
        size=".068 .007",
        rgba=".13 .19 .20 1",
    )
    arm = ET.SubElement(world, "body", name="crank", euler="0 0 .95", pos=vec([x, y, 0.016]))
    ET.SubElement(
        arm,
        "joint",
        name="angle",
        type="hinge",
        axis="0 0 1",
        range=vec([0, TURN]),
        damping=".004",
        frictionloss=".012",
    )
    box(
        arm,
        "pointer",
        (RADIUS / 2, 0, 0.005),
        (RADIUS / 2 + 0.009, 0.009, 0.005),
        0.025,
        (0.67, 0.71, 0.72),
    )
    ET.SubElement(
        arm,
        "geom",
        name="knob",
        type="cylinder",
        pos=vec([RADIUS, 0, 0.031]),
        size=".014 .021",
        mass=".025",
        rgba=".92 .31 .09 1",
        friction="1.3 .005 .0001",
    )


class Controls:
    def __init__(self, m):
        self.ids = [m.body(k).id for k in ("shuttle", "crank")]
        self.engaged = [False, False]
        self.samples = [0, 0]

    def read(self, d, jaws):
        # Require a sustained two-finger hold at the end of the stroke.
        # A released detent remains active only while the joint stays in range.
        for i, (key, limit) in enumerate((("travel", 0.055), ("angle", 1.04))):
            at_stop = d.joint(key).qpos[0] >= limit
            held = all(self.ids[i] in contacts for contacts in jaws)
            self.samples[i] = self.samples[i] + 1 if at_stop and held else 0
            self.engaged[i] = bool(at_stop and (self.engaged[i] or self.samples[i] >= 3))
        return tuple(self.engaged)


def trim(a):
    x, y = SLIDE
    b = a.w.find('.//body[@name="shuttle"]')
    for s in (-1, 1):
        a.block((x - 0.032, y + s * 0.022, 0.0143), (0.056, 0.002, 0.0005), "9aabac")
        for end in (-0.087, 0.023):
            a.cyl((x + end, y + s * 0.022, 0.015), 0.0028, 0.001, "d2c6ad")
    for i in range(9):
        a.block(
            (x - i * 0.008, y, 0.0145), (0.0006, 0.012, 0.0005), "f0bd63" if i < 7 else "67e3bd"
        )
    for i in range(-2, 3):
        a.block((0, i * 0.005, 0.054), (0.012, 0.001, 0.0008), "144445", b)
    x, y = PIVOT
    b = a.w.find('.//body[@name="crank"]')
    a.ring((x, y, 0.014), 0.065, 0.0018, "99acae", n=36)
    a.cyl((0, 0, 0.007), 0.016, 0.006, "4d5556", b)
    a.cyl((0, 0, 0.014), 0.008, 0.002, "d4dedb", b)
    for j in range(13):
        t = 0.95 + TURN * j / 12
        a.line(
            (x + 0.058 * math.cos(t), y + 0.058 * math.sin(t), 0.015),
            (x + 0.063 * math.cos(t), y + 0.063 * math.sin(t), 0.015),
            0.0013,
            "cc4224" if j < 5 else "86f3a3",
        )
    a.cyl((RADIUS, 0, 0.052), 0.012, 0.001, "e6af55", b)
    a.cyl((RADIUS, 0, 0.053), 0.007, 0.0008, "5a3420", b)
    a.block((RADIUS, 0, 0.054), (0.005, 0.001, 0.0006), "f5db96", b)

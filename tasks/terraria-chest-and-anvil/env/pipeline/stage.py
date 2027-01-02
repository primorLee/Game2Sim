"""Shared fixtures. Every interactive part has a named contact geometry."""

import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np

from .hardware import DECK, MOUNT, robot_xml, vec


class Bench:
    def __init__(self, key, base):
        self.key = key
        self.xml = robot_xml(key, base)
        opts = ET.SubElement(self.xml, "custom")
        for k, v in {
            "fallback.environment_light_intensity": 36200,
            "fallback.environment_light_diffuse_scale": 0.23,
            "bloom.enabled": 1,
            "bloom.strength": 0.14,
            "cg.exposure": 0.77,
            "cg.vibrance": 1.14,
            "ao.bent_normals": 1,
            "shadows.map_size": 2048,
            "cg.tone_mapping": "aces",
            "bloom.quality": "high",
            "shadows.type": "pcss",
        }.items():
            ET.SubElement(
                opts,
                "text" if isinstance(v, str) else "numeric",
                name="filament." + k,
                data=str(v),
            )
        self.world = self.xml.find("worldbody")
        self.box("floor", (0, 0, -0.06), (6, 6, 0.12))
        self.box("bench", (0, -0.646, DECK - 0.046), (1.42, 0.68, 0.092))
        for x in (-0.609, 0.609):
            for y in (-0.855, -0.391):
                self.box(
                    f"leg{x}_{y}", (x, y, (DECK - 0.092) / 2), (0.096, 0.096, DECK - 0.092)
                )
        self.box("cabinet", (0, -0.626, 0.440), (1.22, 0.625, 0.352))
        self.box("shelf", (0, -0.634, 0.124), (1.16, 0.54, 0.072))
        for i in (-1, 1):
            self.box("wall" + str(i), (i * 1.825, -0.2, 1.36), (0.206, 4.63, 2.92))
            self.cylinder("barrel" + str(i), (i * 0.906, -0.54, 0.332), 0.221, 0.664)
            self.cylinder("lamp" + str(i), (i * 0.906, -0.54, 0.759), 0.048, 0.182)
        if key in MOUNT:
            y, z = MOUNT[key]
            self.box("pedestal", (0, y, z / 2), (0.194, 0.194, z))

    def cylinder(self, name, xyz, r, h):
        return ET.SubElement(
            self.world,
            "geom",
            type="cylinder",
            name=name,
            pos=vec(xyz),
            size=vec((r, 0.5 * h)),
            solref=".006 1",
        )

    def build(self):
        return mj.MjModel.from_xml_string(ET.tostring(self.xml, encoding="unicode"))

    def box(self, name, xyz, size, body=None, **props):
        attr = dict(
            type="box",
            name=name,
            pos=vec(xyz),
            size=vec(np.multiply(size, 0.5)),
            solref=".006 1",
            friction="0.85 0.004 0.0008",
        )
        attr.update({k: str(v) for k, v in props.items()})
        return ET.SubElement(self.world if body is None else body, "geom", **attr)

    def slide(self, name, xyz, axis, stroke, **props):
        body = ET.SubElement(self.world, "body", name=name, pos=vec(xyz))
        ET.SubElement(
            body,
            "joint",
            type="slide",
            axis=vec(axis),
            name=name,
            range=vec((0, stroke)),
            solreflimit=".004 1",
            **{k: str(v) for k, v in props.items()},
        )
        return body

    def drawer(self, x):
        """Metal supply tray. Hook behind its front rail and pull it out."""
        slide = self.slide(
            "drawer", (x, -0.665, DECK), (0, 1, 0), 0.125, damping=4, frictionloss=0.72
        )
        self.box("sled", (0, 0.058, 0.009), (0.113, 0.237, 0.014), slide, mass=0.27)
        self.box("rail", (0, 0.163, 0.032), (0.072, 0.018, 0.050), slide, mass=0.095)
        self.box("lip", (0, -0.054, 0.021), (0.112, 0.011, 0.014), slide, mass=0.025)
        for i, sign in enumerate((-1, 1)):
            self.box(
                f"guide{i}", (sign * 0.052, 0, 0.020), (0.008, 0.107, 0.014), slide, mass=0.014
            )
        for i in (-1, 1):
            self.box(
                "slidewall" + str(i),
                (x + i * 0.056, -0.766, DECK + 0.066),
                (0.006, 0.159, 0.058),
            )
        self.box("hood", (x, -0.754, DECK + 0.105), (0.123, 0.206, 0.030))

    def plunger(self, xy):
        """Momentary workbench pedal. Its spring returns it between operations."""
        for i in (-1, 1):
            self.box(
                "guide_x" + str(i),
                (xy[0] + i * 0.027, xy[1], DECK + 0.008),
                (0.020, 0.047, 0.016),
            )
            self.box(
                "guide_y" + str(i),
                (xy[0], xy[1] + i * 0.027, DECK + 0.008),
                (0.034, 0.020, 0.016),
            )
        body = self.slide(
            "plunger",
            (*xy, DECK),
            (0, 0, -1),
            0.022,
            damping=8,
            stiffness=210,
            frictionloss=0.12,
        )
        self.box("cap", (0, 0, 0.056), (0.068, 0.062, 0.015), body, mass=0.074)
        self.box("stem", (0, 0, 0.039), (0.026, 0.026, 0.029), body, mass=0.027)

    def stock(self, name, pos, half, mass, active=True, friction=0.83, base=DECK):
        body = ET.SubElement(
            self.world,
            "body",
            name=name,
            gravcomp=str(int(not active)),
            pos=vec((*pos, base + half[2] + 0.00035) if active else pos),
        )
        ET.SubElement(body, "freejoint", name=name + "_joint")
        self.box(
            name,
            (0, 0, 0),
            np.multiply(half, 2),
            body,
            mass=mass,
            friction=f"{friction} .004 .0005",
        )
        return body

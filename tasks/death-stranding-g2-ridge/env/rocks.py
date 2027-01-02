"""Convex basalt outcrops on the walkable banks. One mesh per physical rock."""

import math
import random
from xml.etree.ElementTree import SubElement as add


def rim(xml, mid):
    rng = random.Random(309)
    world = xml.find("worldbody")
    asset = xml.find("asset")
    for side in (-1, 1):
        for i in range(87):
            x = i * 0.68 - 4 + rng.uniform(-0.18, 0.18)
            if abs(x - mid) < 1.85 or abs(x - 16) < 3 or x > 47 or x < 0:
                continue
            if side < 0 and x < mid and i % 4:
                continue
            y = side * rng.uniform(2.68, 3.15)
            radius = min(abs(y) - 2.05, rng.uniform(0.36, 0.86))
            height = rng.uniform(0.28, 1.05)
            points = []
            for level, scale in [(-0.77, 0.92), (0.35, 1), (0.92, 0.65)]:
                for k in range(7):
                    angle = k * math.tau / 7 + rng.uniform(-0.12, 0.12)
                    points.extend(
                        [
                            math.cos(angle) * scale * radius,
                            math.sin(angle) * scale * radius,
                            height * (level + rng.uniform(-0.14, 0.14)),
                        ]
                    )
            label = f"basalt{side + 1}_{i}"
            add(asset, "mesh", name=label, vertex=" ".join(f"{p:.5f}" for p in points))
            add(
                world,
                "geom",
                name=label,
                type="mesh",
                mesh=label,
                pos=f"{x} {y} -.04",
                rgba=".35 .39 .39 1",
            )

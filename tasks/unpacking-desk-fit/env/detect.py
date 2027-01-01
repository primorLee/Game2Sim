"""Translate footprints and contacts to the three puzzle predicates."""
import math

from env.layout import COLUMNS, DESK_Y


def contained(bounds, center, size):
    low, high = bounds
    return all(center[k] - size[k] / 2 <= low[k] and high[k] <= center[k] + size[k] / 2
               for k in (0, 1))


def read(world, body):
    b = world.b
    bounds = b.getAABB(body)
    on_desk = contained(bounds, (0, DESK_Y), (1.92, .41))
    slot = None
    if on_desk:
        for i, (x, size) in enumerate(zip(COLUMNS, world.scene["pads"])):
            if contained(bounds, (x, DESK_Y), size):
                slot = i
                break
    v, w = b.getBaseVelocity(body)
    settled = (on_desk and math.hypot(*v) < .025 and math.hypot(*w) < .16
               and not b.getContactPoints(body, world.robot)
               and any(c[9] > 0 for c in b.getContactPoints(body, world.desk)))
    return on_desk, slot, settled

"""Physical delivery predicates and stable entry/exit detection."""

import math

from env.rules import BAY, HZ


def inside(bounds):
    (xmin, ymin, _), (xmax, ymax, _) = bounds
    left, right, bottom, top = BAY
    return left <= xmin and xmax <= right and bottom <= ymin and ymax <= top


def delivery_state(world, body):
    b = world.b
    entered = inside(b.getAABB(body))
    if not entered:
        return False, False
    floor_support = any(contact[9] > 0 for contact in b.getContactPoints(body, world.floor))
    gripper_contact = bool(b.getContactPoints(body, world.robot))
    linear, angular = b.getBaseVelocity(body)
    settled = math.hypot(*linear) < 0.035 and math.hypot(*angular) < 0.22
    return entered, entered and floor_support and not gripper_contact and settled


class Delivery:
    def __init__(self):
        self.stable_ticks = 0
        self.credited = False

    def update(self, entered, resting, lenient=False):
        if lenient:
            resting = entered
        self.stable_ticks = self.stable_ticks + 1 if resting else 0
        credited = self.stable_ticks >= (1 if lenient else HZ // 3)
        change = credited != self.credited
        self.credited = credited
        if change:
            return "delivered" if credited else "removed"
        return None

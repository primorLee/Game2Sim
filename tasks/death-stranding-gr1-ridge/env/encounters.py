"""Original patrol scanner, sound-sensitive drift and hinged field ladder."""

from math import hypot, sin
from xml.etree.ElementTree import SubElement as add


def equipment(xml, plan):
    world = xml.find("worldbody")
    mid, rises = plan["paths"][3]
    lane = rises.index(min(rises))
    y = plan["bends"][3] + (1 - lane) * 1.16
    # A passive ladder on a bank-mounted pin. The hand must tip it past vertical.
    ladder = add(
        world, "body", name="ladder", pos=f"{mid - 1.36} {y} .014", euler="0 -.038 0"
    )
    add(
        ladder,
        "joint",
        name="deploy",
        axis="0 1 0",
        range="0 1.61",
        damping="2.8",
        armature=".12",
        solreflimit=".005 1",
    )
    for side in [-1, 1]:
        add(
            ladder,
            "geom",
            type="box",
            pos=f"0 {side * 0.334} 1.36",
            size=".014 .027 1.36",
            mass=".41",
            rgba=".83 .57 .17 1",
        )
    for i in range(20):
        add(
            ladder,
            "geom",
            type="box",
            name=f"rung{i}",
            pos=f"0 0 {(i + 0.5) * 0.136}",
            size=".013 .31 .064",
            mass=".05",
            rgba=".27 .35 .39 1",
        )
    for j in (1, 2):
        x = plan["paths"][j][0]
        drone = add(
            world, "body", name=f"tracker{j}", pos=f"{x - 0.43} {plan['bends'][j]} 1.05"
        )
        for axis, direction in [("x", "1 0 0"), ("y", "0 1 0")]:
            label = f"track{j}{axis}"
            add(drone, "joint", name=label, axis=direction, type="slide", damping=".1")
            add(
                xml.find("actuator"),
                "velocity",
                name=label,
                joint=label,
                kv="7",
                ctrlrange="-1 1",
                forcerange="-4 4",
            )
        color = ".81 .46 .09 1" if j == 1 else ".07 .08 .11 1"

        def shape(pos, size, c=color, kind="box", drone=drone):
            add(
                drone,
                "geom",
                type=kind,
                pos=pos,
                size=size,
                mass=".05",
                rgba=c,
                contype="1",
                conaffinity="1",
            )

        shape("0 0 0", ".14 .14 .10")
        shape("-.144 0 .02", ".01 .118 .031", "1 .05 .02 1")
        for s in (-1, 1):
            if j == 1:
                shape(f"0 {s * 0.19} 0", ".035 .095 .02")
                shape(f"0 {s * 0.29} .03", ".111 .018", ".1 .15 .19 1", "cylinder")
                shape(f"0 {s * 0.29} .056", ".081 .008", ".59 .67 .71 1", "cylinder")
            else:
                for i in range(5):
                    shape(
                        f"{i * 0.05 - 0.1} {s * 0.12} -.31",
                        f".006 {0.34 - i * 0.038}",
                        kind="cylinder",
                    )
                shape(f"0 {s * 0.12} .11", ".02 .02 .19")
    # Keep the conveyor the last actuator for indexed unloading.
    actuators = xml.find("actuator")
    index = actuators.find("position[@joint='index']")
    actuators.remove(index)
    actuators.append(index)


class Patrol:
    def __init__(self, trip, j):
        self.j = j
        self.ax = trip.m.actuator(f"track{j}x").id
        self.pos = trip.d.body(f"tracker{j}").xpos
        self.home = (trip.plan["paths"][j][0] - 0.43, trip.plan["bends"][j])
        self.state = "patrol"
        self.label = "MULE" if j == 1 else "BT"
        self.nearest = 99.0
        self.deadline = 0.0
        self.origin = 0.0
        self.sound = 0.0

    def update(self, t):
        d, g = t.d, t.game
        x, y = d.qpos[:2]
        hx, hy = self.home
        ax, ay = self.pos[:2]
        dist = hypot(x - ax, y - ay)
        self.sound += 0.08 * (hypot(*d.qvel[:2]) - self.sound)
        if self.state == "patrol":
            # The cargo ping is broad. In the mist a quiet approach matters.
            active = dist < 1.58 if self.j == 1 else dist < 1.52 and self.sound > 0.62
            if active:
                self.state = "pursuit"
                g.happen("exposure", region=self.label, distance_m=round(dist, 3))
        if self.state == "pursuit":
            self.nearest = min(self.nearest, dist)
            t.exposure += 0.02
            if dist < 0.43:
                # Breaking a cargo lock requires a lateral move before the
                # second ping. Simply running straight out of range is too late.
                if self.j == 1:
                    self.state = "locked"
                    self.origin = float(y)
                    self.deadline = g.seconds + 1.5
                    self.focus = (ax, ay)
                    g.tell("cargo_lock", window_s=1.5, distance_m=round(dist, 3))
                else:
                    self.state = "caught"
                    g.happen("capture", region=self.label, distance_m=round(dist, 3))
            elif (
                dist > 2.15
                or (self.j == 1 and x > hx + 3.6)
                or (self.j == 2 and dist > 0.86 and self.sound < 0.52)
            ):
                self.state = "escaped"
                g.tell("escaped", region=self.label, closest_m=round(self.nearest, 3))
            if self.state != "pursuit":
                t.exposure = 0.0
        if self.state == "locked":
            t.exposure = max(0.0, self.deadline - g.seconds)
            if abs(y - self.origin) > 0.48 and dist > 0.43:
                self.state = "escaped"
                t.exposure = 0.0
                g.tell(
                    "broke_lock",
                    shift_m=round(abs(y - self.origin), 3),
                    distance_m=round(dist, 3),
                )
            elif g.seconds >= self.deadline:
                self.state = "caught"
                t.exposure = 0.0
                g.happen("capture", region=self.label, distance_m=round(dist, 3))
        if self.state == "caught" and self.j == 1 and abs(ax - x) < 0.8:
            # Disengage sideways before returning home. A direct return can
            # snag the carrier's elbow and drag the patrol into the next zone.
            dx, dy = 0.0, 1.0 if ay > y else -1.0
            speed = 0.6
        elif self.state == "locked":
            dx, dy = self.focus[0] - ax, self.focus[1] - ay
            speed = 0.4
        elif self.state == "pursuit":
            dx, dy = x - ax, y - ay
            speed = 0.57 if self.j == 1 else 0.74
        else:
            dx, dy = hx - ax, hy + 0.155 * sin(g.seconds * 1.9 + self.j) - ay
            speed = 0.36
        scale = min(3.0, speed / max(0.001, hypot(dx, dy)))
        d.ctrl[self.ax : self.ax + 2] = (scale * dx, scale * dy)

"""Evidence at 500 Hz. The controller never writes a switch or a tile angle."""

from env.layout import CLOSED, OPEN


class Dwell:
    def __init__(self, frames):
        self.frames = frames
        self.count = 0

    def update(self, state):
        self.count = self.count + 1 if state else 0
        return self.count >= self.frames


def settled(angles, speeds, selected):
    return all(
        abs(angle - (CLOSED if n in selected else OPEN)) < 0.04 and abs(speed) < 0.15
        for n, (angle, speed) in enumerate(zip(angles, speeds), 1)
    )


class Witness:
    """Require contact during the stroke followed by release and a stable endpoint."""

    def __init__(self, kind):
        self.kind = kind
        self.touch = Dwell(10)
        self.rest = Dwell(35)
        self.tripped = False
        self.contact_samples = 0
        self.active = False

    def update(self, value, speed, touch):
        self.active = touch
        threshold = {"key": 0.005, "tile": 1.12, "bar": 0.026}[self.kind]
        if touch and value > threshold:
            self.contact_samples += 1
        if self.kind == "tile":
            # The freely moving selector can separate and recontact the finger.
            # Require multiple contacts on the sweep and one past vertical.
            if touch and value > 1.57 and self.contact_samples >= 8:
                self.tripped = True
        elif self.touch.update(touch and value > threshold):
            self.tripped = True
        at_rest = (
            abs(value - CLOSED) < 0.04 and abs(speed) < 0.15
            if self.kind == "tile"
            else abs(value) < 0.002 and abs(speed) < 0.012
        )
        self.rest.update(self.tripped and not touch and at_rest)

    @property
    def earned(self):
        return self.tripped and self.rest.count >= self.rest.frames


class Sensors:
    def __init__(self, m, d, tips):
        self.d = d
        self.m = m
        self.fingers = {m.body(name).id for name in tips}
        self.ids = m.geom_bodyid
        self.reset("key")

    def reset(self, kind, n=None):
        self.witness = Witness(kind)
        self.target = self.m.body(f"tile{n}" if kind == "tile" else kind).id
        self.joint = self.d.joint(
            {"key": "spring", "bar": "draw", "tile": f"hinge{n}"}[kind]
        )

    def update(self):
        touching = False
        for a, b in self.d.contact.geom:
            i, j = self.ids[a], self.ids[b]
            if (i == self.target and j in self.fingers) or (
                j == self.target and i in self.fingers
            ):
                touching = True
                break
        self.witness.update(
            float(self.joint.qpos[0]), float(self.joint.qvel[0]), touching
        )

    def stable(self, selected):
        return settled(self.d.qpos[-9:], self.d.qvel[-9:], selected)

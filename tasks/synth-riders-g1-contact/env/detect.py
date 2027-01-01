"""Contact evidence is independent of which motor command was requested."""

from env.rules import NUMBERS


class Detector:
    def __init__(self, cue):
        self.cue = cue
        self.held = {}
        self.fired = False
        self.blocked = False

    def update(self, dt, phase, contacts, travel, head_z):
        if self.fired:
            return None
        cue = self.cue
        if cue.kind == "duck":
            if 1.0 <= phase < 1.25 and head_z >= NUMBERS["clearance"][1]:
                self.blocked = True
            if phase >= 1.25:
                self.fired = True
                return ("head_hit" if self.blocked else "clear", {})
            return None

        pressed = {
            (pad, hand) for pad, hand in contacts if travel[pad] >= NUMBERS["travel"][1]
        }
        if cue.kind == "hold":
            hands = (
                {"both"} if {("left", "left"), ("right", "right")} <= pressed else set()
            )
        else:
            hands = {h for pad, h in pressed if pad == cue.pad}
        self.held = {h: self.held.get(h, 0) + dt for h in hands}
        threshold = NUMBERS["hold" if cue.kind == "hold" else "tap"][1]
        for hand in sorted(self.held):
            if self.held[hand] + 1e-10 >= threshold:
                self.fired = True
                return "contact", dict(hand=hand, pad=cue.pad)
        return None

"""One impulse per contact episode, a debounced switch and a settled parcel."""


class Detector:
    def __init__(self):
        self.impulses = {}
        self.gap = 1.0
        self.held = self.still = 0.0

    def impacts(self, dt, forces):
        hits = [
            (pair, value) for pair, value in self.impulses.items() if pair not in forces
        ]
        self.impulses = {
            pair: self.impulses.get(pair, 0.0) + force * dt
            for pair, force in forces.items()
        }
        return hits

    def press(self, dt, hand, travel):
        self.gap = 0.0 if hand else self.gap + dt
        self.held = self.held + dt if travel >= 0.01 and self.gap <= 0.024 else 0.0
        return hand and self.held >= 0.04 - 1e-8

    def settled(self, dt, on_mat, inside, speed, spin):
        self.still = (
            self.still + dt
            if on_mat and inside and speed < 0.08 and spin < 0.4
            else 0.0
        )
        return self.still >= 0.20 - 1e-8

"""Debounce in physics ticks, independently of controller and camera cadence."""


class Switch:
    def __init__(self):
        self.down = 0
        self.armed = True

    def update(self, displacement, finger):
        if displacement < 0.002 and not finger:
            self.armed = True
        self.down = self.down + 1 if displacement >= 0.006 and finger else 0
        if self.armed and self.down >= 8:
            self.armed = False
            return True
        return False


class Lot:
    def __init__(self):
        self.air = self.rest = self.touch = 0
        self.lifted = False

    def update(self, grip, height, centered, supported, still, free):
        self.air = self.air + 1 if grip and height > 0.095 else 0
        self.lifted |= self.air >= 12
        resting = self.lifted and centered and supported and still
        self.touch = self.touch + 1 if resting else 0
        self.rest = self.rest + 1 if resting and free else 0
        return self.rest >= 32, self.touch >= 32 and not free

"""Public camera and motion interface. No object IDs or ground truth in observations."""


class Tools:
    def __init__(self, robot):
        self._r = robot

    def observe(self):
        return self._r.observe()

    def drive(self, x, y):
        self._r.move("drive", x=x, y=y)

    def lift(self, z):
        self._r.move("lift", z=z)

    def grip(self, half_gap):
        self._r.move("grip", gap=half_gap)

    def transfer(self, x, y, dest_x, dest_y):
        self._r.transfer(x, y, dest_x, dest_y)

    def wait(self, seconds):
        self._r.wait(seconds)

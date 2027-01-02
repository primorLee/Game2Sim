"""Map measured positions into input events, independent of reference commands."""

from math import dist

from env.geometry import PORT


class Detector:
    def __init__(self):
        self.entered = set()
        self.credited = set()

        self.last_stroke = {"feed": 0.0, "power": 0.0}
        self.engaged = {"feed": 0.0, "power": 0.0}

    def stroke(self, game, name, distance, finger_count, threshold):
        # Credit only forward progress made under contact. Retraction erases
        # progress. An impact followed by free sliding cannot operate a latch.
        delta = distance - self.last_stroke[name]
        self.last_stroke[name] = distance
        coupled = finger_count >= (2 if name == "feed" else 1)
        if coupled or delta < 0:
            self.engaged[name] = max(0.0, self.engaged[name] + delta)
        if coupled and distance >= threshold and self.engaged[name] >= 0.75 * threshold:
            return game.latch(name, distance, self.engaged[name])
        return False

    def observe(self, game, rocks, tip, gap, buttons, pinched, touched):
        for name, z in buttons.items():
            if z <= 0.038 and name in touched:
                game.press(name)
        for i, p in enumerate(rocks):
            if i in self.credited:
                continue
            centered = dist(p[:2], PORT) < 0.044
            if not centered or not -0.095 < p[2] <= 0:
                self.entered.discard(i)
                continue
            # Use the exact same intake volume with and without the release rule.
            # A narrow nearby gripper can veto credit but cannot prove a grasp.
            if i in pinched:
                if i not in self.entered:
                    self.entered.add(i)
                    if game.deposit(i, released=False):
                        self.credited.add(i)
                continue
            if gap < 0.049 and dist(tip, p) < 0.045:
                continue
            if game.deposit(i, released=True):
                self.credited.add(i)

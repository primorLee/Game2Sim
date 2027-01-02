"""From motion to events. Needs no simulator, so it can be tested on its own."""


class Presses:
    """Collects the keys that are down together, and hands them over at the moment when all of them are up again."""

    def __init__(self, counts_at, up_at):
        self.counts_at, self.up_at, self.down, self.seen = counts_at, up_at, set(), set()

    def step(self, depths):
        """`depths` maps each key to how deep it is pressed. Returns the set of keys of a finished press, and otherwise None."""
        for key, depth in depths.items():
            if depth >= self.counts_at:
                self.down.add(key)
                self.seen.add(key)
            elif depth <= self.up_at:
                self.down.discard(key)
        if self.down or not self.seen:
            return None
        out, self.seen = self.seen, set()
        return out


class Push:
    """A single button: "down" when its contact closes, "up" when it has come back."""

    def __init__(self, counts_at, up_at):
        self.counts_at, self.up_at, self.down = counts_at, up_at, False

    def step(self, depth):
        if not self.down and depth >= self.counts_at:
            self.down = True
            return "down"
        if self.down and depth <= self.up_at:
            self.down = False
            return "up"
        return None

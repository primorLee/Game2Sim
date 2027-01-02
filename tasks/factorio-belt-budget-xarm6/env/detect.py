"""Fired from Bullet contact points, not from tool arguments."""
class SettledContacts:
    def __init__(self, minimum_steps=14, max_speed=0.065):
        self.minimum_steps = minimum_steps
        self.max_speed = max_speed
        self.counts = {}
        self.fired = set()

    def see(self, pairs):
        """Pair tuples: (item, pad, speed_m_s, held, positive_normal_load)."""
        active = {(i, p) for i, p, v, held, loaded in pairs
                  if not held and loaded and v < self.max_speed}
        self.counts = {pair: self.counts.get(pair, 0) + 1 for pair in active}
        self.fired.intersection_update(active)
        for pair in sorted(active):
            if self.counts[pair] >= self.minimum_steps and pair not in self.fired:
                self.fired.add(pair)
                yield pair

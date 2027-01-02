"""Replan after every delivery using current deadlines and travel estimates."""
import itertools

from env.cast import FIRES


def choose(policy, now, position, layout, expiry, delivered, dawn):
    if policy == "nothing" or (policy == "one_round" and all(delivered)):
        return None
    pending = [j for j in range(3) if expiry[j] <= dawn and delivered[j] < (1 if policy == "one_round" else 2)]

    if not pending:
        return None

    def score(order):
        t = now
        x = position
        late = -1e9
        first = 0
        for n, j in enumerate(order):
            px = layout["wood"][2 * j + delivered[j]][0]
            t += (abs(x - px) + abs(FIRES[j] + 0.021 - px)) / 0.096 + 10
            late = max(late, t - expiry[j])
            x = FIRES[j] + 0.021
            if n == 0:
                first = t
        return (first, t) if policy == "nearest" else (max(0, late), t, late)

    return min(itertools.permutations(pending), key=score)[0]

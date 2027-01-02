"""Shop fixtures in metres. Positive y points away from the cashier."""
import random

KEYS = {k: ((i % 3 - 1) * .041, -.038 - i // 3 * .041)
        for i, k in enumerate([*"123456789C0", "OK"])}
READER = (0., .103)
DROP_X = .148
ROWS = (.157, .095, .033, -.033, -.095, -.157)
HOME = (0., .015, .117, .024)
# A through F. The first three belong to one customer, the last three to the next.
MASS = (.070, .090, .110, .075, .1, .12)


def layout(seed):
    rng = random.Random(seed)
    # The cashier can identify the customers by the colour of the two trays.
    xy = [(rng.randint(-169, -127) / 1000, round(y + rng.randint(-5, 5) / 1000, 3))
          for y in ROWS]
    prices = [rng.randint(105, 159) for _ in ROWS]
    return xy, prices

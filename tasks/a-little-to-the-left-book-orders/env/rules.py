"""Scoring is independent of the simulator. No reference order or policy name required."""

from random import Random

NUMBERS = {
    "count": (None, 6, "books", "adaptation"),
    "limit": (None, 60, "s", "safety stop, not a puzzle deadline"),
    "dwell": (None, 0.15, "s", "settle filter"),
    "tolerance": (None, 0.009, "m", "target center tolerance"),
}
RULES = {
    "order": "Require monotonic height or thickness",
    "unique": "Replace the deliberately weak cumulative visit detector",
}
N = NUMBERS["count"][1]
X = tuple(round(0.12 * (i - 2.5), 3) for i in range(N))
TARGET = -0.115


def monotone(values):
    return all(a < b for a, b in zip(values, values[1:])) or all(
        a > b for a, b in zip(values, values[1:])
    )


def by(books, key):
    return sorted(range(len(books)), key=lambda i: books[i][key])


def layout(seed):
    """Constrained random permutations. No seed is discarded."""
    r = Random(seed)

    def ranks():
        return r.sample(range(N), N)

    h = ranks()
    w = ranks()
    while w in (h, h[::-1]):
        w = ranks()
    light = ranks()
    while light in (h, h[::-1], w, w[::-1]):
        light = ranks()
    return [
        dict(
            height=90 + 12 * h[i],
            thickness=32 + 5 * w[i],
            light=light[i],
            x=round(X[i] + r.randint(-4, 4) * 0.001, 3),
            y=0.115 + r.randint(-6, 6) * 0.001,
        )
        for i in range(N)
    ]


def faults(books):
    errors = []
    if len(books) != N:
        return ["book count"]
    for i, b in enumerate(books):
        if abs(b["x"]) > 0.32 or not 0.10 <= b["y"] <= 0.13:
            errors.append("outside pickup zone")
        if not 30 <= b["thickness"] <= 60 or not 85 <= b["height"] <= 155:
            errors.append("outside gripper envelope")
        if i and b["x"] - books[i - 1]["x"] < 0.105:
            errors.append("finger clearance")
    h, w, c = (by(books, k) for k in ("height", "thickness", "light"))
    if w in (h, h[::-1]) or c in (h, h[::-1], w, w[::-1]):
        errors.append("confounded cue")
    if any(len({b[k] for b in books}) != N for k in ("height", "thickness", "light")):
        errors.append("tied ranks")
    return errors


class Game:
    def __init__(self, books, off=()):
        self.books, self.off = books, set(off)
        if self.off - RULES.keys():
            raise ValueError("unknown switch")
        self.seconds = self.score = 0
        self.events, self.visits, self.slots = [], set(), {}
        self.completed = self.timed_out = self.over = False

    def tell(self, event, **facts):
        self.events.append(
            dict(t=round(self.seconds, 3), event=event, score=self.score, **facts)
        )

    def update(self, slots):
        if self.over or slots == self.slots:
            return
        for j, i in self.slots.items():
            if slots.get(j) != i:
                self.tell("removed", slot=j, book=i)
        for j, i in slots.items():
            if self.slots.get(j) != i:
                self.visits.add(j)
                self.tell("settled", slot=j, book=i)
        self.slots = dict(slots)

    def submit(self):
        if self.over:
            return
        self.over = True
        ids = [self.slots.get(j) for j in range(N)]
        distinct = set(ids) == set(range(N))
        matches = [
            k
            for k in ("height", "thickness")
            if distinct and monotone([self.books[i][k] for i in ids])
        ]
        if not distinct:
            reason = "missing or repeated book"
            if "unique" in self.off and len(self.visits) == N:
                self.tell("duplicate_credit")
                self.completed = True
                reason = "fault injection: all bays visited"
        elif matches or "order" in self.off:
            self.completed = True
            reason = "valid order" if matches else "ordering disabled"
        else:
            reason = "neither dimension is monotone"
        self.score = int(self.completed)
        self.tell(
            "solved" if self.completed else "rejected",
            reason=reason,
            order=ids,
            matched=matches,
        )

    def tick(self, t):
        if not self.over:
            self.seconds = round(t, 6)
            if self.seconds >= NUMBERS["limit"][1]:
                self.over = self.timed_out = True
                self.tell("simulation_cap")

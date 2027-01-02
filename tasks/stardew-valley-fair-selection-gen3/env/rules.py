"""A fair judge with no dependence on the robot or the simulator."""

from collections import Counter
from itertools import combinations

# Standard quality, no professions. Values and sources in RULES.md.
GOODS = {
    "starfruit jelly": ("artisan", 1550),
    "pumpkin pickles": ("artisan", 690),
    "melon jelly": ("artisan", 550),
    "pumpkin": ("vegetable", 320),
    "melon": ("fruit", 250),
    "milk": ("animal", 125),
}
BANDS = (20, 90, 200, 300, 400)
NUMBERS = {
    "base": (14, 14, "points", "source: Fair, base points"),
    "slots": (9, 9, "slots", "source: Fair, number of items"),
    "category": (5, 5, "points", "source: Fair, categories"),
    "cap": (30, 30, "points", "source: Fair, categories"),
    "first": (90, 90, "points", "source: Fair, placement"),
    "price_bands": (BANDS, BANDS, "g", "source: Fair, normal quality"),
    "watchdog": (None, 150.0, "s", "own choice: finite budget for stalled policies"),
}
RULES = {
    "distinct_categories": "A represented category earns its bonus only once.",
    "current_occupancy": "Only goods still on display at judging count.",
}


def breakdown(items, distinct=True):
    """Return separate components so a reviewer can audit partial boards."""
    if len(items) > 9:
        raise ValueError("at most nine slots")
    goods = [GOODS[x] for x in items]
    n_categories = len({k for k, _ in goods}) if distinct else len(goods)
    item_points = sum(1 + sum(price >= t for t in BANDS) for _, price in goods)
    return dict(
        base=14, quantity=2 * len(items) - 9, items=item_points, categories=min(30, 5 * n_categories)
    )


def score(items, distinct=True):
    return sum(breakdown(items, distinct).values())


def select(stock, by_price=False):
    """Maximize the fair score or the sale price over the very same candidate sets."""

    def utility(ids):
        names = [stock[i] for i in ids]
        price = sum(GOODS[name][1] for name in names)
        return (0 if by_price else score(names)), price

    return max(combinations(range(len(stock)), 9), key=utility)


class Game:
    def __init__(self, stock, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"unknown rules {unknown}")
        self.off, self.stock = set(off), tuple(stock)
        self.seconds = self.score = 0.0
        self.over = self.completed = self.timed_out = False
        self.board, self.visits, self.events = {}, {}, []

    def tell(self, event, **facts):
        self.events.append(dict(t=round(self.seconds, 3), event=event, score=self.score, **facts))

    def happen(self, event, **facts):
        if self.over:
            return
        if event == "placed":
            index, cell = facts["item"], facts["cell"]
            if not 0 <= cell < 9 or not 0 <= index < len(self.stock):
                raise ValueError("invalid goods or slot")
            if self.board.get(cell) == index:
                return
            if index in self.board.values() or cell in self.board:
                raise ValueError("remove the old occupant before moving an exhibit")
            self.board[cell] = self.visits[cell] = index
            self.tell(event, **facts, name=self.stock[index], occupied=len(self.board))
        elif event == "removed":
            cell = facts["cell"]
            if self.board.get(cell) != facts["item"]:
                raise ValueError("removal disagrees with current board")
            del self.board[cell]
            self.tell(event, **facts, occupied=len(self.board))
        elif event in ("score_card", "category_selector"):
            self.tell(event, **facts)
        elif event == "bell":
            self.tell(event, **facts)
            if self.visits != self.board:
                self.tell("vacated_slot", current=len(self.board), visited=len(self.visits))
            board = self.visits if "current_occupancy" in self.off else self.board
            items = [self.stock[i] for i in board.values()]
            parts = breakdown(items, "distinct_categories" not in self.off)
            self.score = sum(parts.values())
            self.over, self.completed = True, self.score >= NUMBERS["first"][1]
            self.tell(
                "first_place" if self.completed else "below_90",
                inventory=dict(Counter(items)),
                parts=parts,
                occupied=len(self.board),
            )
        else:
            raise ValueError(event)

    def tick(self, dt):
        if dt < 0:
            raise ValueError("time must advance")
        if self.over:
            return
        self.seconds += dt
        if self.seconds >= NUMBERS["watchdog"][1] - 1e-8:
            self.over = self.timed_out = True
            self.tell("simulation_watchdog")

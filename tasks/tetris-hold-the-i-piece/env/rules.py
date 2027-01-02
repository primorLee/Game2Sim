"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator, so the rules can be tested in a second, and they
stay the same when the robot or the simulator changes. RULES.md says where each rule and number comes from.

One round is a short puzzle of Tetris with the modern rules: a well of ten columns that already holds a stack,
five tetrominoes in a fixed order, one hold place, and a goal of 800 points.
"""

COLS, ROWS = 10, 8

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "single": (100, 100, "points", "source: tetris.wiki/Scoring, at level 1"),
    "double": (300, 300, "points", "source: tetris.wiki/Scoring, at level 1"),
    "triple": (500, 500, "points", "source: tetris.wiki/Scoring, at level 1"),
    "tetris": (800, 800, "points", "source: tetris.wiki/Scoring, at level 1"),
    "flat_line": (None, 200, "points", "own choice: points of each line when the rule lines_at_once is off, a quarter of a Tetris"),
    "goal": (None, 800, "points", "own choice: what the round asks for, one Tetris"),
    "pieces": (None, 5, "pieces", "own choice: how many tetrominoes one round deals"),
    "round_s": (None, 600.0, "s", "own choice: the clock of the round"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "lines_at_once": "lines that clear together are worth more than the same lines one by one. Off: every line gives flat_line points",
    "queue_order": "only the piece at the front of the queue, or the one in hold, may be played. Off: any piece may be played",
    "round_clock": "the round ends after round_s",
}

# the cells of each tetromino as it is dealt, (column, row), rows counted upward
SHAPES = {
    "I": ((0, 0), (1, 0), (2, 0), (3, 0)),
    "O": ((0, 0), (1, 0), (0, 1), (1, 1)),
    "T": ((0, 0), (1, 0), (2, 0), (1, 1)),
    "S": ((0, 0), (1, 0), (1, 1), (2, 1)),
    "Z": ((1, 0), (2, 0), (0, 1), (1, 1)),
    "J": ((0, 0), (1, 0), (2, 0), (0, 1)),
    "L": ((0, 0), (1, 0), (2, 0), (2, 1)),
}


def turned(name, turns):
    """The cells of a piece after `turns` quarter turns to the left, moved so that the smallest column and row are 0."""
    cells = list(SHAPES[name])
    for _ in range(turns % 4):
        cells = [(-r, c) for c, r in cells]
    c0, r0 = min(c for c, _ in cells), min(r for _, r in cells)
    return sorted((c - c0, r - r0) for c, r in cells)


def drop(board, name, turns, col):
    """The cells where a piece comes to rest when it is dropped straight down with its left edge at column `col`."""
    shape = turned(name, turns)
    if col < 0 or col + max(c for c, _ in shape) >= COLS:
        return None
    row = ROWS
    while row > 0 and all((col + c, row - 1 + r) not in board for c, r in shape):
        row -= 1
    cells = [(col + c, row + r) for c, r in shape]
    return cells if all(r < ROWS for _, r in cells) else None


def clear(board):
    """Takes the full rows out. Returns the new board and the rows that were full."""
    full = [r for r in range(ROWS) if all((c, r) in board for c in range(COLS))]
    return {(c, r - sum(f < r for f in full)): kind for (c, r), kind in board.items() if r not in full}, full


class Game:
    def __init__(self, stack, queue, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.board = {tuple(cell): "stack" for cell in stack}
        self.queue = list(queue)            # what has not been played or held yet, the front first
        self.hold, self.hold_used = None, False
        self.left = len(self.queue)         # pieces that are not locked yet
        self.started = False
        self.seconds, self.score, self.lines = 0.0, 0, 0
        self.over = self.completed = self.timed_out = False
        self.events = []
        self.reason = ""

    # --- the trace ---
    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it. A reviewer replays a trial from this."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def end(self, event, completed=False, timed_out=False, **facts):
        self.completed, self.timed_out, self.over = completed, timed_out, True
        self.reason = event
        self.tell(event, **facts)

    # --- what the detectors report ---
    def happen(self, event, **facts):
        if self.over:
            return
        if event == "start_pressed":
            if not self.started:
                self.started = True
                self.tell("round_started")
        elif event == "rests_in_well":
            self._lock(facts["piece"], [tuple(c) for c in facts["cells"]])
        elif event == "rests_on_hold":
            self._hold(facts["piece"])
        else:
            self.tell(event, **facts)

    def _turn(self, piece):
        """Whether this piece may be played now. Playing out of turn ends the round, or is noted if the rule is off."""
        if (self.queue and piece == self.queue[0]) or piece == self.hold:
            return True
        if "queue_order" in self.off:
            self.tell("played_out_of_turn", piece=piece, rule_off="queue_order")
            return True
        self.end("out_of_turn", piece=piece, why=f"{piece} was played while {self.queue[0] if self.queue else self.hold} was the piece to play")
        return False

    def _hold(self, piece):
        if not self.started:
            self.tell("refused", piece=piece, why="the round has not been started")
        elif piece == self.hold:
            return
        elif self.hold is not None or self.hold_used:
            self.tell("refused", piece=piece, why="hold is taken, or was used since a piece locked")
        elif self._turn(piece):
            self.queue.remove(piece)
            self.hold, self.hold_used = piece, True
            self.tell("held", piece=piece)

    def why_not(self, cells):
        """Why a piece cannot lock in these cells, or None. The well lies flat, so this stands in for gravity."""
        if any(not (0 <= c < COLS and 0 <= r < ROWS) for c, r in cells):
            return "a part is outside the well"
        if any(c in self.board for c in cells):
            return "a cell is taken"
        if any((c, up) in self.board for c, r in cells for up in range(r + 1, ROWS)):
            return "it could not have been dropped there"
        if all(r > 0 and (c, r - 1) not in self.board for c, r in cells):
            return "nothing supports it"
        return None

    def _lock(self, piece, cells):
        why = "the round has not been started" if not self.started else self.why_not(cells)
        if not why and piece == self.hold and self.hold_used and self.queue:
            why = "it went into hold in this turn, so another piece has to lock first"
        if why:
            self.tell("refused", piece=piece, why=why)
            return
        if not self._turn(piece):
            return
        if piece == self.hold:
            self.hold = None
        else:
            self.queue.remove(piece)
        self.hold_used = False
        self.left -= 1
        self.board.update({c: piece for c in cells})
        self.tell("locked", piece=piece, cells=sorted(list(c) for c in cells))
        self.board, full = clear(self.board)
        if full:
            n = len(full)
            self.lines += n
            self.score += n * self.number["flat_line"] if "lines_at_once" in self.off else self.number[("single", "double", "triple", "tetris")[n - 1]]
            self.tell("lines_cleared", lines=n, rows=full, **({"rule_off": "lines_at_once"} if "lines_at_once" in self.off else {}))
        if self.score >= self.number["goal"]:
            self.end("goal_reached", completed=True)
        elif self.left == 0:
            self.end("goal_missed", why=f"all pieces are locked with {self.score} of {self.number['goal']} points")

    def tick(self, dt):
        """Call once per step, before the events of the step."""
        if self.over:
            return
        self.seconds += dt
        if self.seconds >= self.number["round_s"] - 1e-9 and "round_clock" not in self.off:
            self.end("round_clock_ended", timed_out=True, why="the clock of the round ran out")

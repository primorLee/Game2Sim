"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator, so the rules can be tested in a second, and they stay
the same when the robot or the simulator changes. RULES.md says where each rule and number comes from.

One round is one level: a board with a fixed start piece and end piece, and a queue of pipe tiles. After a countdown
the flooz leaves the start piece and fills one piece after another. Where it leaves a piece, the next cell must hold
a piece that is open towards it, or the flooz spills and the level is lost. The level is won when the flooz enters
the end piece after it has flowed through at least the minimum number of pieces.
"""

from env.layout import COLS, DIRS, OPPOSITE, PIECES, ROWS

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "countdown_s": (None, 25.0, "s", "own choice: time before the flooz leaves the start piece. The game counts down, RULES.md G4"),
    "fill_s": (None, 20.0, "s", "own choice: time the flooz takes to fill one piece at normal speed"),
    "fast_fill_s": (None, 2.0, "s", "own choice: the same after the valve button was pressed (fast flow, G8)"),
    "min_pieces": (None, 7, "pieces", "own choice: the minimum length of this level. Each level of the game has one (G5)"),
    "points_piece": (50, 50, "points", "G6: 50 for each section until the minimum is reached"),
    "points_extra": (100, 100, "points", "G6: 100 for each section past the minimum"),
    "points_end": (1000, 1000, "points", "G7: 1000 when the flooz enters the end piece"),
    "points_unused": (-100, -100, "points", "G9: -100 for each piece left unused on the board at the end (NES version)"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "flooz_countdown": "the flooz starts by itself when the countdown ends. Off: it waits until the valve button is pressed",
    "filled_locked": "a piece the flooz has filled, or is filling, cannot be taken away: lifting it spills the flooz",
    "fixed_pieces": "the start piece and the end piece belong to the level and cannot be moved: moving one ends the level",
    "queue_order": "the tiles come out of the dispenser in queue order: taking one that is not at the front ends the level",
    "no_turning": "pieces cannot be turned: a tile set into a socket turned from how it lay in the dispenser ends the level",
    "minimum_length": "reaching the end piece wins only after at least min_pieces pieces",
}
SCORED = ("filled", "level_passed")   # the events that score a point each of our own benchmark score


def _step(cell, side):
    dr, dc = DIRS[side]
    return (cell[0] + dr, cell[1] + dc)


class Game:
    def __init__(self, level, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.level = level
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.seconds, self.score, self.points = 0.0, 0, 0
        self.over = self.completed = self.timed_out = False
        self.events, self.reason = [], ""
        self.start_cell = tuple(level["start_cell"])
        self.end_cell = tuple(level["end_cell"])       # where the end piece is now
        self.kind = {q["id"]: q["piece"] for q in level["queue"]}
        self.in_rack = [q["id"] for q in level["queue"]]   # in queue order: the front is in_rack[0]
        self.board = {}                 # cell: id of the tile that rests in it
        self.holding = set()
        self.filled = []                # cells the flooz has filled, in order, without the start piece
        self.flowing = False            # the flooz has left the countdown
        self.fast = False
        self.front = None               # (cell, side it came in by) of the piece that fills now, or the start piece
        self.progress = 0.0             # 0..1 of the piece that fills now
        self.valve_pressed = False

    # --- the trace ---
    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it. A reviewer replays a trial from this."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score, "points": self.points})

    def end(self, event, completed=False, timed_out=False, **facts):
        self.completed, self.timed_out, self.over = completed, timed_out, True
        self.reason = event
        self.tell(event, **facts)

    # --- what a player sees ---
    def distance_left(self):
        """The DIST counter of the game: pieces still to fill before the minimum is reached."""
        return max(0, self.number["min_pieces"] - len(self.filled))

    def countdown_left(self):
        if self.flowing:
            return 0.0
        if "flooz_countdown" in self.off:
            return float("inf")
        return max(0.0, self.number["countdown_s"] - self.seconds)

    def cell_of(self, tile):
        for cell, t in self.board.items():
            if t == tile:
                return cell
        return None

    def filling_cell(self):
        return self.front[0] if self.flowing and self.front else None

    def locked(self, cell):
        """A cell whose piece holds flooz: the start piece once it flows, every filled piece, and the one filling now."""
        if cell is None or not self.flowing:
            return False
        return cell == self.start_cell or cell in self.filled or cell == self.filling_cell()

    # --- what the detectors report ---
    def happen(self, event, **facts):
        if self.over:
            return
        tile = facts.get("tile")
        if event == "pressed":
            self.tell(event, **facts)
            if facts.get("button") == "valve" and not self.valve_pressed:
                self.valve_pressed = True
                self.fast = True
                self.tell("fast_flow")
                if not self.flowing:
                    self._begin()
            return
        if event == "picked_up":
            self.holding.add(tile)
            self.tell(event, **facts)
            if tile in ("start", "end"):
                if "fixed_pieces" in self.off:
                    self.tell("moved_fixed_piece", tile=tile, rule_off="fixed_pieces")
                else:
                    self.tell("moved_fixed_piece", tile=tile)
                    self.end("level_failed", why=f"the {tile} piece is part of the level and was moved")
                    return
                if tile == "start" and self.flowing:
                    self.end("flooz_spilled", why="the start piece was lifted while the flooz ran")
                    return
            if tile in self.in_rack:
                if tile != self.in_rack[0]:
                    if "queue_order" in self.off:
                        self.tell("out_of_queue", tile=tile, front=self.in_rack[0], rule_off="queue_order")
                    else:
                        self.tell("out_of_queue", tile=tile, front=self.in_rack[0])
                        self.end("level_failed", why="a tile was taken from the dispenser before the one at its front")
                        return
                self.in_rack.remove(tile)
            cell = self.cell_of(tile)
            if cell is not None:
                if self.locked(cell):
                    if "filled_locked" in self.off:
                        self.tell("lifted_filled_piece", tile=tile, cell=list(cell), rule_off="filled_locked")
                    else:
                        self.tell("lifted_filled_piece", tile=tile, cell=list(cell))
                        self.end("flooz_spilled", why="a piece with flooz in it was lifted from the board")
                        return
                del self.board[cell]
            return
        if event in ("placed_in_cell", "put_down", "dropped"):
            self.holding.discard(tile)
        if event == "placed_in_cell":
            cell = tuple(facts["cell"])
            facts["cell"] = list(cell)
            told = False
            if facts.get("turned"):
                self.tell(event, **facts)
                told = True
                if "no_turning" in self.off:
                    self.tell("turned_piece", tile=tile, rule_off="no_turning")
                else:
                    self.tell("turned_piece", tile=tile)
                    self.end("level_failed", why="a piece was turned, and pieces cannot be turned")
                    return
            if tile == "end":
                self.end_cell = cell
            elif tile == "start":
                self.start_cell = cell
            elif cell in self.board or cell in (self.start_cell, self.end_cell):
                if told:                   # the game would replace the piece there. Not needed by the plans
                    self.tell("placed_on_top", tile=tile, cell=list(cell))
                else:
                    facts["on_top"] = True
            else:
                self.board[cell] = tile
            if told:
                return
        self.tell(event, **facts)

    # --- the flooz ---
    def _begin(self):
        self.flowing = True
        self.front = (self.start_cell, None)
        self.progress = 0.0
        self.tell("flooz_started", fast=self.fast)

    def _piece_at(self, cell):
        """The open sides of the piece in a cell: the end piece is open to the west, tiles by their kind."""
        if cell == self.end_cell:
            return "W"
        tile = self.board.get(cell)
        return PIECES[self.kind[tile]] if tile else None

    def _leave(self):
        """The piece at the front is full. The flooz goes on into the next cell, or spills."""
        cell, came = self.front
        if cell == self.start_cell:
            out = "E"
        else:
            sides = PIECES[self.kind[self.board[cell]]]
            out = sides.replace(came, "", 1)
            self.filled.append(cell)
            extra = len(self.filled) > self.number["min_pieces"]
            points = self.number["points_extra" if extra else "points_piece"] * (2 if self.fast else 1)
            self.points += points
            self.score += 1
            self.tell("filled", cell=list(cell), piece=self.kind[self.board[cell]], n=len(self.filled), fast=self.fast)
        nxt = _step(cell, out)
        back = OPPOSITE[out]
        if not (0 <= nxt[0] < ROWS and 0 <= nxt[1] < COLS):
            self.end("flooz_spilled", why=f"the flooz ran off the board at {list(cell)}")
            return
        sides = self._piece_at(nxt)
        if sides is None:
            self.end("flooz_spilled", why=f"the flooz reached the empty cell {list(nxt)}", cell=list(nxt))
            return
        if back not in sides:
            self.end("flooz_spilled", why=f"the piece at {list(nxt)} is not open towards {list(cell)}", cell=list(nxt))
            return
        if nxt == self.end_cell:
            self._finish()
            return
        self.front = (nxt, back)
        self.progress = 0.0

    def _finish(self):
        n = len(self.filled)
        if n < self.number["min_pieces"]:
            if "minimum_length" in self.off:
                self.tell("short_pipeline", pieces=n, rule_off="minimum_length")
            else:
                self.end("level_failed", why=f"the flooz reached the end piece after {n} pieces, fewer than the minimum of {self.number['min_pieces']}")
                return
        self.points += self.number["points_end"]
        unused = len([c for c in self.board if c not in self.filled])
        self.points += unused * self.number["points_unused"]
        self.score += 1
        self.tell("level_passed", pieces=n, unused=unused)
        self.end("reached_end_piece", completed=True)

    def tick(self, dt):
        """Call once per control step, after the events of the step."""
        if self.over:
            return
        self.seconds += dt
        if not self.flowing:
            if "flooz_countdown" not in self.off and self.seconds >= self.number["countdown_s"] - 1e-9:
                self._begin()
            return
        self.progress += dt / self.number["fast_fill_s" if self.fast else "fill_s"]
        if self.progress >= 1.0 - 1e-9:
            self._leave()

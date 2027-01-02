"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator, so the rules can be tested in a second, and they
stay the same when the robot or the simulator changes. RULES.md says where each rule and number comes from.

One round is a short piece of Triple Town: a board of 6 by 6 cells that already holds a few pieces, five pieces
that are dealt in a fixed order, and a goal of one hut. Three or more connected equal pieces merge into one piece
of the next kind, which appears where the last of them was laid.

A piece is a name such as "grass_2": its kind, and a number to tell it from the others of its kind.
"""

COLS, ROWS = 6, 6
LADDER = ("grass", "bush", "tree", "hut", "house")

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "group": (3, 3, "pieces", "source: Spry Fox support, How to play Triple Town, and Wikipedia"),
    "grass": (5, 5, "points", "source: Steam guide 2758393589"),
    "bush": (20, 20, "points", "source: Steam guide 2758393589"),
    "tree": (100, 100, "points", "source: Steam guide 2758393589"),
    "hut": (500, 500, "points", "source: Spry Fox support, How to play Robin Bear"),
    "house": (None, 1500, "points", "own choice: not found in a source. No plan of this task builds a house"),
    "super": (2, 2, "times", "source: Spry Fox support, How to play Triple Town: a group of four or more gives a piece of double worth"),
    "deal": (None, 5, "pieces", "own choice: how many pieces one round deals"),
    "merge_s": (None, 0.6, "s", "own choice: time from a piece coming to rest to its merge, and between two merges of a chain"),
    "round_s": (None, 600.0, "s", "own choice: the clock of the round"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "merge_at_last": "the new piece appears where the last piece of the group was laid. Off: at the cell of the group that is best connected to pieces of the new kind",
    "dealt_piece_only": "only the piece that is being dealt may be laid. Off: any piece may be laid, also one from the supply shelf",
    "laid_pieces_stay": "a piece that lies on the board may not be moved by the robot. Off: nothing happens",
    "round_clock": "the round ends after round_s",
}


def kind(piece):
    return piece.split("_")[0]


def neighbours(cell):
    """The cells above, below, left, and right. Diagonals do not connect."""
    c, r = cell
    return [(c + dc, r + dr) for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= c + dc < COLS and 0 <= r + dr < ROWS]


def connected(kinds, cell, what=None):
    """All cells that hang together with `cell` by equal pieces. `kinds` maps a cell to a kind. `what` stands for the kind at `cell`."""
    what = what or kinds[cell]
    found, todo = {cell}, [cell]
    while todo:
        for n in neighbours(todo.pop()):
            if n not in found and kinds.get(n) == what:
                found.add(n)
                todo.append(n)
    return sorted(found)


class Game:
    def __init__(self, board, deal, spare=None, off=()):
        """`board` maps a cell (column, row) to a piece, `deal` is the order of the dealt pieces, and `spare` holds
        for each kind the names of pieces that wait out of sight until a merge makes one appear."""
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.board = {tuple(c): p for c, p in board.items()}
        self.deal = list(deal)              # what has not been laid yet, the piece that is being dealt first
        self.spare = {k: list((spare or {}).get(k, ())) for k in LADDER}
        self.changes = []                   # merges that the simulation still has to show: (pieces that vanish, new piece, its cell)
        self.started = False
        self.seconds, self.score = 0.0, 0
        self.laid = self.merges = self.huts = 0
        self.over = self.completed = self.timed_out = False
        self.events = []
        self.reason = ""
        self._hot, self._wait = None, 0.0   # the cell where the next merge may start, and how long until then

    def kinds(self):
        return {c: kind(p) for c, p in self.board.items()}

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
        elif event == "rests_on_cell":
            self._lay(facts["piece"], tuple(facts["cell"]))
        elif event == "left_its_cell":
            self._moved(facts["piece"])
        else:
            self.tell(event, **facts)

    def _lay(self, piece, cell):
        if piece in self.board.values():
            return
        if not self.started:
            self.tell("refused", piece=piece, why="the round has not been started")
            return
        undealt = not self.deal or piece != self.deal[0]
        facts = {"piece": piece, "cell": list(cell), "why": f"{piece} was laid while {self.deal[0] if self.deal else 'nothing'} was dealt"}
        if undealt and "dealt_piece_only" not in self.off:      # before the chain goes on, so that a hut on its way does not hide it
            self.end("undealt_piece_laid", **facts)
            return
        self.finish_chain()                 # a piece is only laid after the merges of the last one
        if self.over:
            return
        if cell in self.board:
            self.tell("refused", piece=piece, why="the cell is taken")
            return
        if undealt:
            self.tell("undealt_piece_laid", **facts, rule_off="dealt_piece_only")
        if piece in self.deal:
            self.deal.remove(piece)
            self.laid += 1
        self.board[cell] = piece
        self.score += self.number[kind(piece)]
        self.tell("laid", piece=piece, cell=list(cell))
        self._hot, self._wait = cell, self.number["merge_s"]

    def _moved(self, piece):
        cells = [c for c, p in self.board.items() if p == piece]
        if not cells or "laid_pieces_stay" in self.off:
            return
        self.end("laid_piece_moved", piece=piece, cell=list(cells[0]), why=f"{piece} lay on the board and was moved")

    # --- merging ---
    def _place_of_new(self, group, last, new):
        """Where the new piece of a merge appears. This is the rule that the task tests."""
        if "merge_at_last" not in self.off:
            return last
        rest = {c: k for c, k in self.kinds().items() if c not in group}
        return max(group, key=lambda c: (len(connected(rest, c, new)), c == last, c))

    def _merge(self):
        """One step of a chain. Returns whether anything merged."""
        cell = self._hot
        group = connected(self.kinds(), cell)
        old = kind(self.board[cell])
        if len(group) < self.number["group"] or old == LADDER[-1]:
            return False
        new = LADDER[LADDER.index(old) + 1]
        where = self._place_of_new(group, cell, new)
        gone = [self.board.pop(c) for c in group]
        for p in gone:
            self.spare[old].append(p)
        name = self.spare[new].pop(0) if self.spare[new] else f"{new}_x{self.merges}"
        self.board[where] = name
        self.changes.append((gone, name, where))
        self.merges += 1
        self.huts += new == "hut"
        big = len(group) > self.number["group"]
        self.score += self.number[new] * (self.number["super"] if big else 1)
        off = {"rule_off": "merge_at_last"} if "merge_at_last" in self.off else {}
        self.tell("merged", kind=old, group=[list(c) for c in group], into=new, cell=list(where), **({"super": True} if big else {}), **off)
        self._hot = where
        if new == "hut":
            self.end("hut_built", completed=True)
        return True

    def _chain_step(self):
        if self._merge():
            self._wait += self.number["merge_s"]
            return
        self._hot = None
        if not self.deal:
            self.end("goal_missed", why="all dealt pieces are laid and no hut was built")

    def finish_chain(self):
        while self._hot is not None and not self.over:
            self._chain_step()

    def tick(self, dt):
        """Call once per step, before the events of the step."""
        if self.over:
            return
        self.seconds += dt
        if self._hot is not None:
            self._wait -= dt
            if self._wait <= 1e-9:
                self._chain_step()
        if not self.over and self.seconds >= self.number["round_s"] - 1e-9 and "round_clock" not in self.off:
            self.end("round_clock_ended", timed_out=True, why="the clock of the round ran out")

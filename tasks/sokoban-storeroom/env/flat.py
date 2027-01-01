"""The level as a board: every move works at once. The plans run here by the rules alone."""

from env.level import HANDLES, make, moved
from env.rules import Game


class Board:
    def __init__(self, seed, crates=2, off=()):
        self.level = make(seed, crates)
        self.crates, self.man = self.level.crates, self.level.man
        self.game = Game(off, crates)
        self.pull = HANDLES if "no pulling" in self.game.off else ()

    def do(self, move):
        """Plays one move of the search and reports what a detector would report."""
        dx, dy = move.direction
        ahead = (self.man[0] + dx, self.man[1] + dy)
        if move.kind != "walk":
            before = self.crates[move.crate]
            after = (ahead[0] + dx, ahead[1] + dy) if move.kind == "push" else self.man
            self.crates = moved(self.crates, move.crate, after)
            self.game.happen("pushed" if move.kind == "push" else "pulled", crate=move.crate)
            if before in self.level.places:
                self.game.happen("left its place", crate=move.crate)
            if after in self.level.places:
                self.game.happen("stored", crate=move.crate, place=self.level.places.index(after))
        self.man = ahead
        self.game.tick(1.0)


def play(order, seed, crates=2, off=()):
    """Plays an order of places until the level is over or no move helps. Returns the board."""
    from policies.plans import follow

    board = Board(seed, crates, off)
    for move in follow(order, board):
        board.do(move)
        if board.game.over:
            break
    return board

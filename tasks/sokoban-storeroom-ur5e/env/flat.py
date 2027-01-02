"""The level as a board: every move works at once. The plans run here by the rules alone."""

from env.level import HANDLES, before_door, in_the_way, make, moved, shut, way
from env.rules import Game


class Board:
    def __init__(self, seed, off=()):
        self.whole, self.door_open = make(seed), False
        self.crates, self.man = self.whole.crates, self.whole.man
        self.game = Game(off)
        self.pull = HANDLES if "no pulling" in self.game.off else ()

    @property
    def level(self):
        return self.whole if self.door_open else shut(self.whole)

    def open_door(self):
        """Walks to the door and slides it open. Afterward the robot stands beside the doorway. An open door needs no work."""
        if self.door_open:
            return True
        if in_the_way(self.whole, self.crates):
            return False
        steps = way(self.level, self.crates, self.man, before_door(self.whole))
        if steps is None or not self.play(steps):
            return False
        x, y = self.whole.places[0]
        self.man, self.door_open = (x - 1, y + self.whole.slide), True
        self.game.tick(1.0)
        self.game.happen("door opened")
        return True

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

    def play(self, steps):
        """Plays moves one after the other. Returns False when the level is over before the last one."""
        for move in steps:
            self.do(move)
            if self.game.over:
                return False
        return True

    def say(self, event, **facts):
        self.game.tell(event, **facts)


def play(plan, seed, off=()):
    """Plays a plan until it ends. Returns the board."""
    board = Board(seed, off)
    plan(board)
    return board

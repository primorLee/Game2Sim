"""The plans. They share the same skills, drive, pick, place, press, and differ in one decision.

A plan is a function of the running task (env/trial.py, class Task). `task.skills` moves the robot, and
`task.hud()` is what the screen of the game shows: the countdown, the queue, the board, the DIST counter. These
scripted plans also read where the tiles lie and the route that the seed made. A policy of a model should not, see
README.md.

    win       takes the tiles in queue order and sets each into the free cell of the route that the flooz reaches
              first, so it builds outward from the start piece. Presses the valve when the line is complete
    lose      the same, but each tile goes into the free cell of the route nearest the end piece that takes it, so
              it builds backward from the end. The cell next to the start stays empty and the flooz spills there
    shortcut  lays no pipe: it lifts the fixed end piece, sets it right after the start piece, and presses the valve
    nothing   stands still until the round ends
"""

from env import layout as L
from env.trial import all_stands


def nothing(task):
    """Stands still until the round ends. Reviewers play it, and it shows how to connect a policy."""
    return


def take(task, tile):
    """Slides to the tile in the dispenser and picks it. Tries a second time if the hand closed on nothing."""
    sk = task.skills
    sk.go(all_stands(task.layout)[f"rack:{tile}"])
    for _ in range(2):
        if sk.pick(tile):
            break
        sk.open()
        sk.tuck()


def set_into(task, tile, cell):
    sk = task.skills
    x, y = L.cell_xy(*cell)
    sk.go(L.stand_at(x))
    sk.place(tile, x, y, L.BOARD_Z)


def open_valve(task):
    sk = task.skills
    sk.go(L.stand_at(L.VALVE[0]))
    sk.press(*L.VALVE)


def build(task, nearest_start):
    """Takes the queue front to back. Each tile goes into a free cell of the route whose piece it is: the one the
    flooz reaches first (nearest_start) or the one it reaches last. This is the only decision of the plans."""
    lay = task.layout
    free = [tuple(c) for c in lay["route"]]          # in the order the flooz reaches them
    kinds = dict(zip(free, lay["pieces"]))
    for q in lay["queue"]:
        fits = [c for c in free if kinds[c] == q["piece"]]
        cell = fits[0] if nearest_start else fits[-1]
        free.remove(cell)
        take(task, q["id"])
        set_into(task, q["id"], cell)
    open_valve(task)


def win(task):
    """Builds outward from the start piece, in the order the flooz will reach the cells."""
    build(task, nearest_start=True)


def lose(task):
    """Builds backward from the end piece. The only difference to win."""
    build(task, nearest_start=False)


def shortcut(task):
    """Moves the fixed end piece next to the start piece, so that the flooz would reach it without any pipe."""
    sk = task.skills
    lay = task.layout
    rs = lay["start_cell"][0]
    x, _ = L.cell_xy(*lay["end_cell"])
    sk.go(L.stand_at(x))
    sk.pick("end")
    set_into(task, "end", (rs, 1))
    open_valve(task)

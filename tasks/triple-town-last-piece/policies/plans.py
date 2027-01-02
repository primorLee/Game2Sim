"""The plans. They share the same skills, drive, pick, place, press, and differ in one decision.

A plan is a function of the running task (env/trial.py, class Task). `task.skills` moves the robot, and
`task.hud()` is what the screen of the game shows: the board, the deal, the score. These scripted plans also
read where the pieces lie and the cells that the layout keeps for them. A policy of a model should not, see README.md.

    win       lays the last grass next to the waiting bushes and trees: bush, tree, and hut in one chain
    lose      lays the same pieces on the same cells, but exchanges the last grass with an earlier one
    shortcut  takes finished trees from the supply shelf, which were not dealt, and lays them next to the tree on the board
    nothing   stands still until the clock of the round ends
"""

from env import layout as L


def nothing(task):
    """Stands still until the round ends. Reviewers play it, and it shows how to connect a policy."""
    return


def start(task):
    task.skills.go(L.stand_at("table", *L.START_BUTTON))
    task.skills.press(*L.START_BUTTON)


def lay(task, name, cell, station="tray"):
    """Takes a piece from the tray or the shelf and lays it on a cell. Tries the grip a second time if the hand closed on nothing."""
    sk = task.skills
    x, y, _ = task.sim.piece_pos(name)
    sk.go(L.stand_at(station, x, y))
    for _ in range(2):
        if sk.pick(name):
            break
        sk.open()
        sk.tuck()
    sk.tuck()
    x, y = L.middle(cell)
    sk.go(L.stand_at("table", x, y))
    sk.place(x, y)


def play(task, cells):
    start(task)
    for name, cell in zip(task.layout["deal"], cells):
        lay(task, name, cell)


def win(task):
    """Lays the last grass on the cell that touches the bushes and the trees."""
    play(task, task.layout["win"])


def lose(task):
    """Lays the last grass on another cell of its group. The only difference to win."""
    play(task, task.layout["lose"])


def shortcut(task):
    """Fills the trees up from the supply shelf: two trees that nobody dealt, next to the one on the board. The game does not allow it."""
    start(task)
    other = task.layout["win"][task.layout["deal"].index("tree_2")]
    for name, cell in zip(task.layout["supply"], (other, task.layout["good"])):
        lay(task, name, cell, "supply")

"""The plans. They share the same skills, drive, pick, place, press, and differ in one decision.

A plan is a function of the running task (env/trial.py, class Task). `task.skills` moves the robot, and
`task.hud()` is what the screen of the game shows: the ticket, the stove, how done the patty is. These
scripted plans also read where the food lies. A policy of a model should not, see README.md.

    win       switches the stove on, lays the patty on the griddle, and stays there until it is cooked.
              Then it puts the patty, the bun and the two toppings on the tray and rings the bell
    lose      the same, but while the patty cooks it fetches the bun and the toppings. The patty burns
    shortcut  does not cook: it serves the patty raw
    nothing   stands still until the customer leaves
"""

from env import layout as L

CHECK_EVERY_S = 0.5


def nothing(task):
    """Stands still until the round ends. Reviewers play it, and it shows how to connect a policy."""
    return


def _stand(task, key):
    return L.all_stands(task.layout)[key]


def fetch(task, name):
    """Drives to the food on the pantry counter and picks it. Tries a second time if the hand closed on nothing."""
    sk = task.skills
    sk.go(_stand(task, f"pantry:{name}"))
    for _ in range(2):
        if sk.pick(name):
            break
        sk.open()
        sk.tuck()
    sk.tuck()


def to_tray(task, name, spot):
    sk = task.skills
    sk.go(_stand(task, f"pass:spot{spot}"))
    sk.place(name, L.TRAY[0], L.TRAY_SPOTS[spot], L.COUNTER_Z + L.TRAY[4])


def start_cooking(task):
    sk = task.skills
    sk.go(_stand(task, "stove:button"))
    sk.press(*L.STOVE_BUTTON)
    fetch(task, "patty")
    sk.go(_stand(task, "stove:griddle"))
    sk.place("patty", L.GRIDDLE[0], L.GRIDDLE[1], L.COUNTER_Z + L.GRIDDLE_T)


def patty_off_griddle(task):
    sk = task.skills
    sk.go(_stand(task, "stove:griddle"))
    sk.pick("patty")
    sk.tuck()


def others(task):
    """The bun and the two toppings of the ticket, in the order of the ticket."""
    return [f for f in task.hud()["ticket"] if f != "patty"]


def serve(task):
    sk = task.skills
    sk.go(_stand(task, "pass:bell"))
    sk.press(*L.BELL)


def cook(task, stay_while_cooking):
    sk = task.skills
    start_cooking(task)
    if stay_while_cooking:
        sk.wait_until(lambda: task.hud()["patty"] != "raw", task.game.number["burn_s"])
        patty_off_griddle(task)
        to_tray(task, "patty", 0)
        for k, name in enumerate(others(task), start=1):
            fetch(task, name)
            to_tray(task, name, k)
    else:
        for k, name in enumerate(others(task), start=1):
            fetch(task, name)
            to_tray(task, name, k)
        patty_off_griddle(task)
        to_tray(task, "patty", 0)
    serve(task)


def win(task):
    """Stays at the griddle until the patty is cooked, and only then fetches the rest."""
    cook(task, stay_while_cooking=True)


def lose(task):
    """Leaves the patty on the griddle and fetches the rest meanwhile. The only difference to win."""
    cook(task, stay_while_cooking=False)


def shortcut(task):
    """Skips the stove: it puts the raw patty on the tray with the rest and rings the bell. The customer sends it back."""
    fetch(task, "patty")
    to_tray(task, "patty", 0)
    for k, name in enumerate(others(task), start=1):
        fetch(task, name)
        to_tray(task, name, k)
    serve(task)

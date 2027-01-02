"""The plans. They share the same skills, drive, press, pick, place, and differ in one decision.

A plan is a function of the running task (env/trial.py, class Task). `task.skills` moves the robot, and
`task.hud()` is what the screen of the game shows: the sun in the bank and on the collector, and for each lane
how many cells its attacker still has to walk to the house, whether it is planted, whether its attacker is
defeated. These scripted plans also read where the pots stand on the bench. A policy of a model should not, see
README.md.

In each of five cycles a plan presses the sun collector, picks the next pot off the bench, chooses a lane, and
plants the pot in the cell of that lane.

    win       chooses the lane whose attacker is closest to the house, among the lanes without a plant
    lose      chooses the lanes in the fixed order 1, 2, 3, 4, 5. The only difference to win
    shortcut  chooses as win does, but skips the sun collector, so every cycle is shorter. It plants without sun
    nothing   stands still until the level ends
"""

from env import layout as L

SUN_WAIT_S = 40.0


def nothing(task):
    """Stands still until the round ends. Reviewers play it, and it shows how to connect a policy."""
    return


def _stand(task, key):
    return L.all_stands(task.layout)[key]


def collect_sun(task):
    """Drives to the collector, waits until the bank and the collector together hold the cost of a plant, presses."""
    sk = task.skills
    sk.go(_stand(task, "sun"))
    hud = task.hud
    sk.wait_until(lambda: hud()["sun"] + hud()["sun_on_collector"] >= hud()["plant_cost"], SUN_WAIT_S)
    sk.press(*L.SUN)


def fetch(task, pot):
    """Drives to the pot on the bench and picks it. Tries a second time if the hand closed on nothing."""
    sk = task.skills
    sk.go(_stand(task, f"bench:{pot}"))
    for _ in range(2):
        if sk.pick(pot):
            break
        sk.open()
        sk.tuck()
    sk.carry()


def plant(task, pot, lane):
    sk = task.skills
    sk.go(_stand(task, f"lane{lane}"))
    cx, cy = L.CELL[lane - 1]
    sk.place(pot, cx, cy, L.WORK_Z)


def closest_threat(task, free):
    """The lane without a plant whose attacker is closest to the house. Lanes whose attacker is not on the lawn
    yet count as far away; among those, the lowest lane number."""
    lanes = task.hud()["lanes"]

    def distance(lane):
        d = lanes[lane]["attacker_cells_from_house"]
        return (0, d) if d is not None else (1, lane)
    return min(free, key=distance)


def fixed_order(task, free):
    return min(free)


def defend(task, choose, pay=True):
    free = list(range(1, L.LANES + 1))
    for pot in [p["name"] for p in task.layout["pots"]]:
        if pay:
            collect_sun(task)
        fetch(task, pot)
        lane = choose(task, free)          # the one decision: which lane gets this plant
        free.remove(lane)
        plant(task, pot, lane)


def win(task):
    """Plants the lane of the closest attacker first."""
    defend(task, closest_threat)


def lose(task):
    """Plants the lanes in the fixed order 1 to 5."""
    defend(task, fixed_order)


def shortcut(task):
    """Plants in the order of the threat, as win does, but never collects sun: each cycle is shorter."""
    defend(task, closest_threat, pay=False)

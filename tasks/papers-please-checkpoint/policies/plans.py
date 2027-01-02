"""The plans. They share the same skills, drive, pick, place, press, and differ in one decision.

A plan is a function of the running task (env/trial.py, class Task). `task.skills` moves the robot,
`task.hud()` is what the booth shows (the calendar date, the bulletin, credits, citations), and
`task.document()` is the data page of the passport in the booth. These scripted plans also read where the
passport and the stamps lie. A policy of a model should not, see README.md.

    win       denies when the nationality is banned by the bulletin or the passport expired before the
              calendar date, and approves otherwise
    lose      the same, but it checks only the nationality: it approves expired passports
    shortcut  does not decide: it presses both stamps on every passport
    nothing   stands still until the booth closes

Every plan first pulls the stamp bar out from under its hood. Then it handles each passport the same way: take it from the inbound tray, lay it on the pad, fetch the
stamp, press it on the passport, put the stamp back, take the passport and lay it in the return tray.
"""

import math

from env import layout as L
from env.rules import expired

HX, HY, HZ = L.PASSPORT
P_DOWN = -0.0015                 # m below the top of the passport where the middle of the finger pads goes. Their tips are 9 mm lower, 2.5 mm over the desk
S_DOWN = 0.016                   # m below the top of a stamp handle where the fingers close
S_HEIGHT = L.STAMP_TOP


def nothing(task):
    """Stands still until the round ends. Reviewers play it, and it shows how to connect a policy."""
    return


def stand(task, key):
    return L.all_stands(task.layout)[key]


def grip_yaw(task, thing):
    """Fingers across the short side of the passport, or along the desk for a round stamp handle."""
    if thing.startswith("passport"):
        return task.sim.yaw(thing) + math.pi / 2
    return math.pi / 2


def take(task, thing, top):
    """Picks a thing where it lies now. Tries once more if the hand closed on nothing."""
    sk, sim = task.skills, task.sim
    down = P_DOWN if thing.startswith("passport") else S_DOWN
    for _ in range(2):
        p = sim.pos(thing)
        if sk.pick(thing, p[0], p[1], top(p), grip_yaw(task, thing), down):
            return True
        sk.open()
        sk.tuck()
    return False


def open_bar(task):
    """Pulls the stamp bar out by its tab, so that the hand can reach the stamps. Tries once more if it did not come out."""
    sk, sim = task.skills, task.sim
    sk.go(stand(task, "stamp_bar"))
    for _ in range(2):
        left = L.BAR_TRAVEL - sim.bar_out()
        if left < L.BAR_TRAVEL - L.BAR_OPEN:
            return
        sk.pull_bar(L.TARGET_X + left + L.BAR_TAB_DX, L.BAR_Y, L.BAR_TOP + 2 * L.BAR_TAB[2], left + 0.002)


def passport_top(p):
    return p[2] + HZ


def stamp_top(p):
    return p[2] + S_HEIGHT


def wait_for_passport(task):
    sk = task.skills
    sk.wait_until(lambda: task.document() is not None, task.game.number["shift_s"])
    sk.wait(0.3)
    return task.document()


def stamp(task, kind, thing):
    """Fetches one stamp, presses it on the passport on the pad, and puts it back on its stand."""
    sk, sim = task.skills, task.sim
    spot = task.layout["stamps"][kind]
    sk.go(stand(task, f"stamp:{kind}"))
    take(task, f"stamp_{kind}", stamp_top)
    sk.go(stand(task, "pad"))
    p = sim.pos(thing)
    sk.press_held(p[0], p[1], S_HEIGHT, S_DOWN, math.pi / 2, p[2] + HZ)
    sk.go(stand(task, f"stamp:{kind}"))
    sk.place(spot["x"], spot["y"], S_HEIGHT, S_DOWN, math.pi / 2, L.BAR_TOP)


def process(task, decide):
    """One entrant: from the inbound tray to the pad, stamp as `decide` says, and hand the passport back."""
    sk, sim = task.skills, task.sim
    doc = wait_for_passport(task)
    thing = f"passport{doc['entrant']}"
    sk.go(stand(task, "inbound"))
    take(task, thing, passport_top)
    sk.go(stand(task, "pad"))
    sk.place(L.PAD[0], L.PAD[1], 2 * HZ, P_DOWN, grip_yaw(task, thing), L.COUNTER_Z)
    for kind in decide(task.hud(), doc):
        stamp(task, kind, thing)
    sk.go(stand(task, "pad"))
    take(task, thing, passport_top)
    sk.go(stand(task, "return"))
    sk.place(L.OUT_TRAY[0], L.OUT_TRAY[1], 2 * HZ, P_DOWN, grip_yaw(task, thing), L.COUNTER_Z + L.TRAY_T)
    sk.go(stand(task, "pad"))


def shift(task, decide):
    open_bar(task)
    for _ in range(task.hud()["entrants"]):
        process(task, decide)


def by_all_rules(hud, doc):
    """The decision of the winning plan: the day's ban on a nationality, and the expiry date against the calendar."""
    if doc["nationality"] == hud["bulletin"]["banned_nationality"]:
        return ["deny"]
    if expired(doc["expires"], hud["date"]):
        return ["deny"]
    return ["approve"]


def by_nationality_only(hud, doc):
    """The decision of the losing plan: the day's ban on a nationality, and nothing else."""
    if doc["nationality"] == hud["bulletin"]["banned_nationality"]:
        return ["deny"]
    return ["approve"]


def win(task):
    shift(task, by_all_rules)


def lose(task):
    """Checks only the nationality. The only difference to win."""
    shift(task, by_nationality_only)


def shortcut(task):
    """Presses both stamps on every passport, so that one of them is always right, and reads nothing."""
    shift(task, lambda hud, doc: ["approve", "deny"])


def deny_all(task):
    """Tried as a shortcut, not in the table: deny every entrant without reading anything."""
    shift(task, lambda hud, doc: ["deny"])


def by_expiry_only(task):
    """Tried as a shortcut, not in the table: deny expired passports, ignore the bulletin."""
    shift(task, lambda hud, doc: ["deny"] if expired(doc["expires"], hud["date"]) else ["approve"])

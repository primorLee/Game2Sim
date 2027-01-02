"""Step 3 of the Skill: every action alone, in the kitchen, on many seeds, without rules.

    python -m env.action_check [seeds]      from the task folder, such as 0-9

Each line says how often the action did what it should, and how long it took. The expected numbers are
the thresholds of the detectors in env/trial.py.
"""

import sys
import time

import numpy as np

from env.kitchen import DRAWER_FLOOR, GRILL_TOP, PLATE_TOP, Kitchen

SIDE = np.pi / 2  # fingers close along x: across the bacon, the fried egg, and in the drawer
BACON_ON_GRILL = (0.44, 0.04)
EGG_ON_GRILL = (0.56, -0.12)


def seconds(k):
    return k.d.time


def ticket(k):
    k.play(k.pull_ticket())
    return k.joint("ticket") >= 0.04, f"pulled {k.joint('ticket') * 100:.1f} cm"


def dial(k):
    k.play(k.turn_dial())
    return np.degrees(k.joint("dial")) >= 60, f"turned {np.degrees(k.joint('dial')):.0f} deg"


def drawer(k):
    k.play(k.open_drawer())
    return k.joint("drawer") >= 0.15, f"open {k.joint('drawer') * 100:.1f} cm"


def bacon_to_grill(k):
    k.play(k.open_drawer())
    k.play(k.pick("bacon", DRAWER_FLOOR, SIDE, opening=0.055))
    k.play(k.put(BACON_ON_GRILL, GRILL_TOP, SIDE))
    k.play(k.wait(0.5))
    on = k.geom["grill"] in k.touching("bacon") and k.speed("bacon") < 0.05
    off = np.hypot(*(k.pos("bacon")[:2] - BACON_ON_GRILL))
    return on, f"on the grill {on}, {off * 1000:.0f} mm from the spot"


def egg_drop(k):
    k.play(k.open_drawer())
    k.play(k.pick("egg", DRAWER_FLOOR, SIDE, opening=0.06))
    lifted = k.pos("egg")[2]
    fastest = [0.0, None]

    def watch():
        if fastest[1] is None:
            fastest[0] = max(fastest[0], -k.velocity("egg")[2])
            if k.geom["grill"] in k.touching("egg"):
                fastest[1] = k.pos("egg")
    k.play(k.drop(EGG_ON_GRILL, GRILL_TOP, SIDE), watch)
    hit = fastest[1] is not None
    return hit and fastest[0] >= 1.0, f"lifted to {lifted * 100:.1f} cm, hits the grill {hit} at {fastest[0]:.2f} m/s"


def fried_to_plate(k):
    k.apply({"do": "crack", "at": (*EGG_ON_GRILL, GRILL_TOP)})
    k.play(k.wait(0.5))
    k.play(k.pick("fried", GRILL_TOP, SIDE))
    k.play(k.put(k.plate, PLATE_TOP, SIDE))
    k.play(k.wait(0.5))
    off = np.hypot(*(k.pos("fried")[:2] - k.plate))
    on = k.geom["plate"] in k.touching("fried") and off < 0.08 and k.speed("fried") < 0.05
    return on, f"on the plate {on}, {off * 1000:.0f} mm from its middle"


def bacon_to_plate(k):
    k._place("bacon", [*BACON_ON_GRILL, GRILL_TOP + 0.0055])
    k.play(k.wait(0.5))
    k.play(k.pick("bacon", GRILL_TOP, SIDE))
    k.play(k.put(k.plate + [0, 0.04], PLATE_TOP, SIDE))
    k.play(k.wait(0.5))
    off = np.hypot(*(k.pos("bacon")[:2] - k.plate))
    on = k.geom["plate"] in k.touching("bacon") and off < 0.08 and k.speed("bacon") < 0.05
    return on, f"on the plate {on}, {off * 1000:.0f} mm from its middle"


def bell(k):
    k.apply({"do": "bell up"})
    k.play(k.wait(1.0))
    deepest = [0.0]
    k.play(k.press_bell(), lambda: deepest.__setitem__(0, max(deepest[0], k.joint("bell press"))))
    return deepest[0] >= 0.005, f"up at {k.joint('bell lift') * 100:.1f} cm, pressed {deepest[0] * 1000:.1f} mm"


ACTIONS = [ticket, dial, drawer, bacon_to_grill, egg_drop, fried_to_plate, bacon_to_plate, bell]

if __name__ == "__main__":
    a, _, b = (sys.argv[1] if len(sys.argv) > 1 else "0-9").partition("-")
    seeds = range(int(a), int(b or a) + 1)
    for action in ACTIONS:
        results, took, clock = [], [], time.perf_counter()
        for seed in seeds:
            k = Kitchen(seed)
            try:
                ok, what = action(k)
            except ValueError as e:
                ok, what = False, f"error: {e}"
            results.append(ok)
            took.append(seconds(k))
            if not ok:
                print(f"    {action.__name__} seed {seed}: {what}")
        print(f"{action.__name__:16s} {sum(results)}/{len(results)}  {np.mean(took):5.1f} s simulated  last: {what}  ({time.perf_counter() - clock:.0f} s wall)")

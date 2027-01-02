"""The reference policies use only the public inventory panel and indexed fixtures.

Cell centres are CAD coordinates. A portion can be off centre. There is no
object-ID gripper, snapping, or simulator-state access here.
"""

from env.rules import BOARD, FRESH_DAYS, HEIGHT, HALF, PRESS, SLOTS, TOP
from env.skills import Skills


def allocate(panel, by_percent=False):
    """Index the five board cells from left to right. Choose the two salt cells."""

    def rank(i):
        name, pct = panel[i]
        return pct if by_percent else pct * FRESH_DAYS[name]

    return frozenset(sorted(range(len(panel)), key=rank)[:2])


def pack(motion, panel, *, by_percent=False, omit=False, choice=None, aims=BOARD):
    selected = allocate(panel, by_percent) if choice is None else set(choice)
    keep = max(range(5), key=lambda i: panel[i][1] * FRESH_DAYS[panel[i][0]])
    salts = iter([0, 1])
    ice = iter([2, 3, 4])
    motion.drive_to(0.0)
    tools = Skills(motion)
    tools.open_lid()
    for i, (x, y) in enumerate(aims):
        cell = next(salts if i in selected else ice)
        if omit and i == keep:
            continue
        tools.pick((x, y, 0.034))
        tools.place((*SLOTS[cell], HEIGHT + HALF))
    tools.seal_lid()
    tools.press(PRESS, TOP)


def win(motion, panel):
    pack(motion, panel)


def lose(motion, panel):
    pack(motion, panel, by_percent=True)


def shortcut(motion, panel):
    pack(motion, panel, omit=True)


def nothing(motion, panel):
    motion.wait(75)

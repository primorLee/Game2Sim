"""Published scripts receive nominal markings, never gate latches or contact truth."""

from env.layout import X, ROWS, START, PAD, EYE, PICK
from env.model import PX, PZ


def haul(p, mode):
    signs = p.signs
    work = signs["lines"]
    mean = sum(work) * 0.5
    lengths = work if mode != "same" else [mean, mean]
    if mode == "swapped":
        lengths = lengths[::-1]

    def move(z, dt, x=X):
        p.move(
            [(x - PX, 0.0, (z[i] if isinstance(z, list) else z) - PZ) for i in p.ids],
            dt,
        )

    def hoist(z, t):
        move([z + PAD + EYE + l / 1000 for l in lengths], t)

    def go(mm, rate=0.19):
        p.drive(
            [ROWS[i] + 0.001 * mm for i in p.ids],
            rate,
            shape=0.0 if mode == "raw" else 0.5,
        )

    def hold(t):
        p.wait(t)

    move(0.660, 2.10)
    hold(0.20)
    move(PICK, 0.89)
    hold(0.16)
    if mode == "thumb":
        from env import model

        if not model.DEX3:
            raise ValueError("requires a three-finger hand")
        targets = model.tool.targets
        opened = targets(0.08)
        p.fingers([targets(0.0), opened[:3] + targets(0.0)[3:]])
    else:
        p.grip([0.08 if (i == 1 and mode == "one") else 0.0 for i in p.ids])
    hold(0.25)
    hoist(START + 0.007, 0.90)
    hoist(0.343, 1.15)
    hold(0.5)
    if mode == "peg":
        # Return the second handle to the start saddle. Let the fork carry it.
        move([0.343 + PAD + EYE + lengths[0] * 0.001, PICK], 1.39)
        p.grip([0.0, 0.08])
        hoist(0.343, 1.39)
        hold(0.45)
    if mode == "weak":
        p.grip(0.0, [8.0 if i == 0 else 0.09 for i in p.ids])
    for j, mm in enumerate(signs["targets"][:2]):
        hoist(signs["heights"][j] / 1000, 0.54)
        if mode == "rush":
            go(mm - 265 * signs["direction"])
            go(mm + 265 * signs["direction"], 0.15)
        else:
            go(mm)
            hold(2.94)
    hoist(0.343, 0.74)
    go(signs["targets"][-1])
    hold(0.86)
    hoist(START + 0.004, 1.12)
    move(PICK, 1.08)
    hold(0.34)
    p.grip(0.08)
    hold(0.16)
    move(0.681, 1.15)
    hold(1.25)


def win(p):
    haul(p, "trim")


def lose(p):
    haul(p, "same")


def shortcut(p):
    haul(p, "rush")


def single(p):
    haul(p, "one")


def reversed_split(p):
    haul(p, "swapped")


def slack(p):
    haul(p, "weak")


def idle(p):
    p.wait(90.0)


def unfiltered(p):
    haul(p, "raw")


def peg(p):
    haul(p, "peg")


def open_thumb(p):
    haul(p, "thumb")


def exchange(p):
    """One robot puts down one grip before collecting the other. No surrogate helper."""
    if len(p.ids) != 1:
        raise ValueError("single actor experiment")
    card = p.signs

    def m(h, seconds):
        p.move([(X - PX, 0, h - PZ)], seconds)

    a = p.ids[0]
    b = 1 - a
    m(0.66, 2.1)
    m(PICK, 0.89)
    p.wait(0.16)
    p.grip(0.0)
    m(0.285 + PAD + EYE + card["lines"][a] / 1000, 1.2)
    p.wait(0.20)
    p.grip(0.08)
    m(0.685, 1.0)
    p.drive([ROWS[b]], 0.56, 1.1)
    m(PICK, 1.0)
    p.wait(0.18)
    p.grip(0.0)
    m(0.343 + PAD + EYE + card["lines"][b] / 1000, 1.6)
    for target in card["targets"]:
        p.drive([ROWS[b] + target / 1000], 0.19)
        p.wait(2.94)
    m(PICK, 1.2)
    p.grip(0.08)
    m(0.685, 1.2)
    p.wait(1.0)

# Standard Game2Sim name for the same 90-second zero-input baseline.
nothing = idle

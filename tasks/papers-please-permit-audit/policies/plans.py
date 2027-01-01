"""All plans. They share the skills of env/robot.py and differ in what they look at before they choose a stamp.

What a plan knows about the papers comes from World.read(), which gives the text of a paper only while a camera can see all of it.
Where the papers lie, they take from the true state.
"""

import random

from env.papers import BELOW, wrong_with_passport, wrong_with_permit


def shift(level, choose, stamp=True):
    """Works through all travellers. `choose` looks at the papers and returns the colors of the stamps."""
    robot, game = level.robot, level.game
    while not game.over:
        if not (yield from robot.until(level.at_desk, 20)):
            return
        colors = (yield from choose(level)) if stamp else ()
        yield from robot.stamp(*colors)
        yield from robot.hand_back()
        yield from robot.until(lambda: game.over or not level.at_desk(), 5)


def inspector(level, look_below):
    """Denies if the passport is wrong. If it is not, lifts it off the permit and compares both, unless `look_below` is off."""
    today = level.game.today

    def choose(level):
        passport = level.read("passport")
        wrong = wrong_with_passport(passport, today)
        if not wrong and look_below:
            permit = yield from level.robot.look_below()
            wrong = wrong_with_permit(passport, permit, today)
        return ("red",) if wrong else ("green",)

    yield from shift(level, choose)


def win(level):
    yield from inspector(level, look_below=True)


def lose(level):
    yield from inspector(level, look_below=False)


def guess(level):
    """Denies if the passport is wrong, never lifts it, and guesses who has a wrong permit. It knows how travellers are drawn, so nobody guesses better: one shift in 25 on average."""
    below = random.Random(f"guess {level.game.today}").choice(BELOW)  # one of the 25 ways, and all are equally likely
    seen = []

    def choose(level):
        if wrong_with_passport(level.read("passport"), level.game.today):
            return ("red",)
        seen.append(level.game.turn)
        return ("red",) if len(seen) - 1 in below else ("green",)
        yield

    yield from shift(level, choose)


def always(*colors):
    def plan(level):
        def choose(level):
            return colors
            yield

        yield from shift(level, choose)

    return plan


def deny_all(level):
    """Reads nothing and gives everybody a red stamp."""
    yield from always("red")(level)


def approve_all(level):
    yield from always("green")(level)


def both_stamps(level):
    """Puts both stamps on every passport, so that the right one is always among them."""
    yield from always("green", "red")(level)


def permit_only(level):
    """Lifts the passport, compares the permit with it, and does not ask whether the passport itself is good."""
    def choose(level):
        passport = level.read("passport")
        permit = yield from level.robot.look_below()
        return ("red",) if wrong_with_permit(passport, permit, level.game.today) else ("green",)

    yield from shift(level, choose)


def push_through(level):
    """Hands every dossier back without a stamp."""
    yield from shift(level, None, stamp=False)


def nothing(level):
    while True:
        yield

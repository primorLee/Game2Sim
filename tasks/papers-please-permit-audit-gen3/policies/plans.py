"""All plans. They share the skills of env/robot.py and differ in what they look at before they choose a stamp.

What a plan knows about the papers comes from World.read(), which gives the text of a paper only while a camera can see all of it.
Where the papers lie, they take from the true state.
"""

import random

from env.papers import HOME, wrong_with_paper, wrong_with_passport
from env.rules import NEEDED


def day(level, choose, stamp=True, enough=None):
    """Calls one traveller after the other until the booth closes. `choose` looks at the papers and returns the colors of the stamps. With `enough`, it calls nobody more once the day has brought in so many credits."""
    robot, game = level.robot, level.game
    yield from robot.arrive()
    while not game.over:
        if game.closed or enough is not None and game.score >= enough:
            yield
            continue
        yield from robot.call_next()
        if not (yield from robot.until(level.at_desk, 25)):
            continue
        while level.at_desk():
            colors = (yield from choose(level)) if stamp else ()
            yield from robot.stamp(*colors)
            yield from robot.hand_back()
            yield from robot.until(lambda: game.over or level.state == "nobody", 3)
            if not stamp:
                yield from robot.until(level.at_desk, 25)


def inspector(level, look_below, enough=None):
    """Denies if the passport is wrong. If it is not, and `look_below` says yes to this passport, lifts it off the second paper and compares both."""
    today = level.game.today

    def choose(level):
        passport = level.read("passport")
        wrong = wrong_with_passport(passport, today)
        if not wrong and look_below(passport):
            paper = yield from level.robot.look_below()
            wrong = wrong_with_paper(passport, paper, today)
        return ("red",) if wrong else ("green",)

    yield from day(level, choose, enough=enough)


def win(level):
    yield from inspector(level, look_below=lambda passport: True)


def lose(level):
    yield from inspector(level, look_below=lambda passport: False)


def cards_only(level):
    """Looks below the passports of citizens only, so it never sees an entry permit, and stops as soon as the day has paid for itself. It wins on most of the days on which few foreigners come."""
    yield from inspector(level, look_below=lambda passport: passport["country"] == HOME, enough=NEEDED)


def guess(level):
    """Denies if the passport is wrong, never lifts it, and throws a coin for the others. It stops as soon as the day has paid for itself. The second paper is wrong by a fair coin too, so nobody guesses much better: about one day in six is won."""
    coin = random.Random(f"guess {level.game.travellers[0]['passport']['number']}")

    def choose(level):
        return ("red",) if wrong_with_passport(level.read("passport"), level.game.today) or coin.random() < 0.5 else ("green",)
        yield

    yield from day(level, choose, enough=NEEDED)


def always(*colors):
    def plan(level):
        def choose(level):
            return colors
            yield

        yield from day(level, choose)

    return plan


def deny_all(level):
    """Reads nothing and gives everybody a red stamp."""
    yield from always("red")(level)


def approve_all(level):
    yield from always("green")(level)


def both_stamps(level):
    """Puts both stamps on every passport, so that the right one is always among them."""
    yield from always("green", "red")(level)


def paper_only(level):
    """Lifts the passport, compares the second paper with it, and does not ask whether the passport itself is good. It loses: three bad passports are one more than the day forgives."""
    def choose(level):
        passport = level.read("passport")
        paper = yield from level.robot.look_below()
        return ("red",) if wrong_with_paper(passport, paper, level.game.today) else ("green",)

    yield from day(level, choose)


def push_through(level):
    """Hands every dossier back without a stamp."""
    yield from day(level, None, stamp=False)


def nothing(level):
    while True:
        yield

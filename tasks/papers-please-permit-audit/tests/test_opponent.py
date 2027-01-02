"""Somebody who wants to win without looking at a second paper: what they could try, and how far it gets them.

Four ways: make the traveller react, go by time, always do the same, and go by anything else that can be seen.
The first tests need no simulator. The twins do: two levels that differ in nothing but the text of a hidden paper have to run alike, number by number.
"""

import itertools
import math
import random
import unittest

from env import layout as lay
from env.papers import CARD_FLAWS, HOME, PASSPORT_FLAWS, PERMIT_FLAWS, TODAY, wrong_with_passport
from env.papers import test_of as flaws_of
from env.rules import NEEDED, Game, penalty

try:
    import numpy as np
    from env import arms
    from interface import Session

    MISSING = None if all((arms.DOWNLOADS / folder).is_dir() for folder in arms.this_robot().folders) else "the model of the robot is missing, run env/get_robot.py"
except ImportError as fault:
    MISSING = str(fault)

SEEDS = range(100)
MANY = range(2000)
DATE = TODAY.isoformat()
SERVED = 17  # more than anybody gets through in a day without lifting a passport


def twin(traveller):
    """The same traveller with the other kind of second paper: a right one in place of a wrong one, and the other way around."""
    passport, paper = traveller["passport"], dict(traveller["paper"])
    if traveller["flaw"]:
        paper = {"kind": "card", "name": passport["name"], "born": passport["born"]} if passport["country"] == HOME else {"kind": "permit", "name": passport["name"], "number": passport["number"], "expires": "1999-01-01"}
    else:
        paper["name"] = "OTTO KRAL" if passport["name"] != "OTTO KRAL" else "ANNA DORN"
    return {**traveller, "paper": paper}


def good_ones(plan):
    return [(i, t) for i, t in enumerate(plan["travellers"]) if t["flaw"] not in PASSPORT_FLAWS]


def wins(verdicts):
    """Whether the day is won at any time with these verdicts, right or wrong. Somebody who sees the credits can stop there."""
    return lay.most_money(verdicts) >= NEEDED


class Tricks(unittest.TestCase):
    def test_no_reaction_before_the_verdict_tells_anything(self):
        """Hand the papers back without a stamp, with a paper missing, with a stamp beside the page, or wait. Everybody reacts in the same way."""
        for seed in SEEDS:
            for _, traveller in good_ones(lay.layout_of(seed))[:10]:
                told = []
                for one in (traveller, twin(traveller)):
                    game = Game([one, traveller])
                    game.call()
                    game.happen("papers_arrive")
                    game.tick(10)
                    answers = [game.takes(True), game.takes(False)]
                    game.happen("papers_refused", reason=answers[0])
                    game.happen("stamp_missed", color="green")
                    answers.append(game.takes(True))
                    for color in ("green", "red"):
                        game.happen("stamped", color=color)
                        answers.append(game.takes(True))
                    told.append((answers, list(game.events), game.seconds, game.score))
                self.assertNotEqual(bool(flaws_of(traveller, DATE)), bool(flaws_of(twin(traveller), DATE)))
                self.assertEqual(*told)

    def test_always_the_same(self):
        """Fixed rows of stamps, learnt by heart, with the three bad passports always seen. None is much better than a coin, which wins 17 %. All red, all green, and both by turns are among them."""
        days = [[t["flaw"] for t in lay.layout_of(seed)["travellers"][:SERVED]] for seed in MANY]
        dice, rows = random.Random(5), [[False] * SERVED, [True] * SERVED, [i % 2 == 0 for i in range(SERVED)], [i % 2 == 1 for i in range(SERVED)]]
        rows += [[dice.random() < 0.5 for _ in range(SERVED)] for _ in range(26)]
        for row in rows:
            won = sum(wins([flaw in PASSPORT_FLAWS or red == (flaw is not None) for red, flaw in zip(row, day)]) for day in days) / len(days)
            self.assertLess(won, 0.22, row)
        for row in rows[:2]:
            self.assertEqual(sum(wins([red == (flaw is not None) for red, flaw in zip(row, day)]) for day in days), 0)

    def test_nothing_in_sight_goes_with_a_wrong_second_paper(self):
        """All that can be seen or timed before the passport is lifted, in groups. In each group half of the second papers are wrong, up to chance."""
        groups, memory = {}, {False: [], True: []}
        for seed in MANY:
            plan = lay.layout_of(seed)
            before = None
            for i, t in good_ones(plan):
                p, (x, y, turn) = t["passport"], t["passport_at"]
                facts = {"turn": i, "country": p["country"], "city": p["city"], "first name": p["name"].split()[0], "last name": p["name"].split()[1], "letter": p["number"][0],
                         "first digit": p["number"][2], "last digit": p["number"][-1], "digits": sum(map(int, p["number"][2:])) // 8, "year it ends": p["expires"][:4], "month it ends": p["expires"][5:7],
                         "born": p["born"][:3], "near or far": int((x - lay.DOC_X) * 1000), "left or right": int(y * 1000), "turned": int(math.degrees(turn) * 2)}
                wrong = t["flaw"] is not None
                if before is not None:
                    memory[before].append(wrong)
                before = wrong
                for name, value in facts.items():
                    told = groups.setdefault((name, value), [0, 0])
                    told[0] += wrong
                    told[1] += 1
        for before, after in memory.items():  # some lines are drawn again, so the last verdict tells a little. RULES.md says how far that goes
            self.assertLess(abs(sum(after) / len(after) - 0.5), 0.04, before)
        big = {key: (wrong, count) for key, (wrong, count) in groups.items() if count >= 200}
        self.assertGreater(len(big), 150)
        for key, (wrong, count) in big.items():
            self.assertLess(abs(wrong / count - 0.5) / math.sqrt(0.25 / count), 5.5, key)

    def test_how_much_of_the_look_below_can_be_left_out(self):
        """This needs the lifting, so it is no way around it. Two citations a day are free, as in the game, so somebody who forgets one of the six checks still wins four days of five or more. Who forgets half of them wins less often."""
        kinds, days = (*PERMIT_FLAWS, *CARD_FLAWS), [[t["flaw"] for t in lay.layout_of(seed)["travellers"][:13]] for seed in range(400)]
        won = lambda checks: sum(wins([f is None or f in PASSPORT_FLAWS or f in checks for f in day]) for day in days) / len(days)
        self.assertGreater(min(won(set(kinds) - {one}) for one in kinds), 0.70)
        half = [won(set(three)) for three in itertools.combinations(kinds, 3)]
        self.assertLess(max(half), 0.75)
        self.assertLess(won({"old_ticket"}), 0.10)  # who only asks what kind of paper it is


@unittest.skipIf(MISSING, MISSING)
class Twins(unittest.TestCase):
    def play(self, plan):
        """Waits, sends the papers back unstamped, looks from close by, sends them back again, and then stamps. Keeps all that a player can see, except for the text of the papers."""
        from env.world import World

        play = Session(level=World(plan, Game(plan["travellers"])))
        level, kept = play.level, []

        def until(true, most_s):
            for _ in range(round(most_s / 0.02)):
                if true():
                    return
                play.wait(0.02)
                kept.append((play.look(pictures=False), level.data.qpos.copy(), level.data.qvel.copy(), level.data.cfrc_ext.copy(), [level.sees(c, "paper", sharp=0) for c in ("desk", "robot/wrist")]))
            self.fail("it did not happen")

        def use(tool, **words):
            self.assertEqual(play.start(tool, **words), "started")
            until(lambda: play.task is None, 30)

        use("call_next")
        until(level.at_desk, 25)
        for _ in range(2):
            use("push_drawer")
            until(lambda: not level.at_desk() or level.game.turn, 5)
            until(level.at_desk, 10)
            use("look_at", x=lay.DOC_X, y=0.0)
        x, y, _, turn = level.pose_of("passport")
        use("stamp", color="green", y=y + lay.VISA[0] * math.cos(turn))
        self.assertEqual([e["event"] for e in level.game.events], ["called", "papers_arrive", "papers_refused", "papers_arrive", "papers_refused", "papers_arrive", "stamped"])
        use("push_drawer")
        until(lambda: level.game.turn, 5)
        return kept, level.game

    def test_a_hidden_paper_changes_nothing_until_the_verdict(self):
        seed = next(s for s in range(50) if not lay.layout_of(s)["travellers"][0]["flaw"])
        plan = lay.layout_of(seed)
        (one, game), (other, other_game) = self.play(plan), self.play({**plan, "travellers": [twin(plan["travellers"][0]), *plan["travellers"][1:]]})
        self.assertEqual((game.right, other_game.right, other_game.citations), (1, 0, 1))  # the two do differ
        before = lambda kept: [row for row in kept if not row[0]["travellers_left"]]  # until the verdict
        self.assertEqual(len(before(one)), len(before(other)))
        self.assertGreater(len(before(one)), 500)
        for (told, *numbers, seen), (told_2, *numbers_2, seen_2) in zip(before(one), before(other)):
            self.assertEqual(told, told_2)
            self.assertEqual(seen, [0.0, 0.0])
            self.assertEqual(seen_2, [0.0, 0.0])
            for a, b in zip(numbers, numbers_2):
                self.assertTrue(np.array_equal(a, b))


if __name__ == "__main__":
    unittest.main()

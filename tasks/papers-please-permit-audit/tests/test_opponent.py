"""Somebody who wants to win without looking at a permit: what they could try, and that it tells them nothing.

Four ways: make the traveller react, go by time, always do the same, and go by anything else that can be seen.
The first tests need no simulator. The twins do: two levels that differ in nothing but the text of a hidden permit have to run alike, number by number.
"""

import itertools
import math
import unittest

from env import layout as lay
from env.papers import BELOW, LOOK_GOOD
from env.papers import test_of as flaws_of
from env.papers import wrong_with_passport
from env.rules import Game

try:
    import numpy as np
    from env.scene import ROBOT
    from interface import Session

    MISSING = None if ROBOT.is_file() else "the model of the robot is missing, run env/get_robot.py"
except ImportError as fault:
    MISSING = str(fault)

SEEDS = range(200)
MANY = range(5000)


def twin(traveller):
    """The same traveller with the other kind of permit: a right one in place of a wrong one, and the other way around."""
    passport, permit = traveller["passport"], dict(traveller["permit"])
    if traveller["flaw"]:
        permit = {"name": passport["name"], "number": passport["number"], "expires": "1999-01-01"}
    else:
        permit["number"] = permit["number"][:-1] + str((int(permit["number"][-1]) + 1) % 10)
    return {**traveller, "permit": permit}


def good_ones(plan):
    return [(i, t) for i, t in enumerate(plan["travellers"]) if not wrong_with_passport(t["passport"], plan["today"])]


class Tricks(unittest.TestCase):
    def test_no_reaction_before_the_verdict_tells_anything(self):
        """Hand the papers back without a stamp, with a paper missing, with a stamp beside the page, or wait. Everybody reacts in the same way."""
        for seed in SEEDS:
            plan = lay.layout_of(seed)
            for _, traveller in good_ones(plan):
                told = []
                for one in (traveller, twin(traveller)):
                    game = Game(plan["today"], [one, *plan["travellers"][1:]])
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
                self.assertNotEqual(bool(flaws_of(traveller, plan["today"])), bool(flaws_of(twin(traveller), plan["today"])))
                self.assertEqual(*told)

    def test_always_the_same(self):
        """Every fixed row of six stamps, with no look at anything, and every fixed row for the five with a good passport."""
        blind, top = {}, {}
        for seed in MANY:
            plan = lay.layout_of(seed)
            right = tuple(t["flaw"] is not None for t in plan["travellers"])
            blind[right] = blind.get(right, 0) + 1
            right = tuple(t["flaw"] is not None for _, t in good_ones(plan))
            top[right] = top.get(right, 0) + 1
        self.assertLess(max(blind.values()) / len(MANY), 0.045)  # 1 in 30 at best: red for all but one
        self.assertLess(max(top.values()) / len(MANY), 0.06)

    def test_nothing_in_sight_goes_with_a_wrong_permit(self):
        """All that can be seen or timed before the passport is lifted, in groups. In each group 56 % of the permits are wrong, up to chance."""
        groups = {}
        for seed in MANY:
            plan = lay.layout_of(seed)
            good = good_ones(plan)
            bad_at = next(i for i in range(lay.TRAVELLERS) if i not in [k for k, _ in good])
            for nth, (i, t) in enumerate(good):
                p, (x, y, turn) = t["passport"], t["passport_at"]
                facts = {"turn": i, "how many good ones before": nth, "after the one with a wrong passport": i > bad_at, "what was wrong there": plan["travellers"][bad_at]["flaw"], "month": plan["today"][5:7],
                         "first drawer": int(10 * plan["drawer_first"]), "country": p["country"], "city": p["city"], "first name": p["name"].split()[0], "last name": p["name"].split()[1], "letter": p["number"][0],
                         "first digit": p["number"][2], "last digit": p["number"][-1], "digits": sum(map(int, p["number"][2:])) // 8, "year it ends": p["expires"][:4], "month it ends": p["expires"][5:7],
                         "near or far": int((x - lay.DOC_X) * 1000), "left or right": int(y * 1000), "turned": int(math.degrees(turn) * 2)}
                for name, value in facts.items():
                    told = groups.setdefault((name, value), [0, 0])
                    told[0] += t["flaw"] is not None
                    told[1] += 1
        big = {key: (wrong, count) for key, (wrong, count) in groups.items() if count >= 200}
        self.assertGreater(len(big), 120)
        for key, (wrong, count) in big.items():
            self.assertLess(abs(wrong / count - 0.56) / math.sqrt(0.56 * 0.44 / count), 4.5, key)  # once in more than a thousand runs of this test

    def test_half_a_check_of_the_permit_is_not_enough(self):
        """Somebody who lifts the passport and compares only a part of the permit. This needs the lifting, so it is no way around it."""
        parts = ("permit_number", "permit_name", "permit_expired")
        won = {}
        for many in (1, 2):
            for part in itertools.combinations(parts, many):
                won[part] = sum(all(t["flaw"] in part for _, t in good_ones(plan) if t["flaw"]) for plan in map(lay.layout_of, range(2000))) / 2000
        self.assertEqual(won["permit_expired",], 0)  # nobody gets by with the permit alone, without comparing it
        self.assertLess(max(won["permit_number",], won["permit_name",]), 0.13)
        self.assertLess(max(won.values()), 0.56)
        for part in (("permit_number", "permit_expired"), ("permit_name", "permit_expired")):  # who never compares the name, and who never compares the number: 25.2 % each
            self.assertTrue(0.2 < won[part] < 0.3, (part, won[part]))

    def test_citations_seen_live_raise_the_score_and_win_no_more_shifts(self):
        """Somebody who lifts nothing, but sees after each stamp whether it was a citation, and guesses the next one from that. The score rises to 65.3 points, worked out, and the clean shifts stay at 4 %."""

        def more_wrong(seen):
            """Whether the next permit is wrong in at least half of the ways that are left."""
            left = [who for who in BELOW if all((i in who) == wrong for i, wrong in enumerate(seen))]
            return 2 * sum(len(seen) in who for who in left) >= len(left)

        def best(seen=()):
            """The most travellers with a good passport that can be judged right on average, in units of one way of 25."""
            left = [who for who in BELOW if all((i in who) == wrong for i, wrong in enumerate(seen))]
            if len(seen) == LOOK_GOOD or not left:
                return 0
            wrong = sum(len(seen) in who for who in left)
            return max(wrong, len(left) - wrong) + best((*seen, True)) + best((*seen, False))

        self.assertEqual(1 + best() / len(BELOW), 3.92)  # of six, and the one with a wrong passport is always right
        right, clean = 0, 0
        for seed in MANY:
            seen, hits = (), 1
            for _, t in good_ones(lay.layout_of(seed)):
                hits += more_wrong(seen) == (t["flaw"] is not None)
                seen += (t["flaw"] is not None,)
            right, clean = right + hits, clean + (hits == lay.TRAVELLERS)
        self.assertAlmostEqual(right / len(MANY), 3.92, delta=0.06)
        self.assertLess(clean / len(MANY), 0.06)


@unittest.skipIf(MISSING, MISSING)
class Twins(unittest.TestCase):
    def play(self, plan):
        """Waits, sends the papers back unstamped, looks from close by, sends them back again, and then stamps. Keeps all that a player can see, except for the text of the papers."""
        from env.world import World

        play = Session(level=World(plan, Game(plan["today"], plan["travellers"])))
        level, kept = play.level, []

        def until(true, most_s):
            for _ in range(round(most_s / 0.02)):
                if true():
                    return
                play.wait(0.02)
                kept.append((play.look(pictures=False), level.data.qpos.copy(), level.data.qvel.copy(), level.data.cfrc_ext.copy(), [level.sees(c, "permit", sharp=0) for c in ("desk", "robot/wrist")]))
            self.fail("it did not happen")

        def use(tool, **words):
            self.assertEqual(play.start(tool, **words), "started")
            until(lambda: play.task is None, 30)

        until(level.at_desk, 10)
        for _ in range(2):
            use("push_drawer")
            until(lambda: not level.at_desk() or level.game.turn, 5)
            until(level.at_desk, 10)
            use("look_at", x=lay.DOC_X, y=0.0)
        x, y, _, turn = level.pose_of("passport")
        use("stamp", color="green", y=y + lay.VISA[0] * math.cos(turn))
        self.assertEqual([e["event"] for e in level.game.events], ["papers_arrive", "papers_refused", "papers_arrive", "papers_refused", "papers_arrive", "stamped"])
        use("push_drawer")
        until(lambda: level.game.turn, 5)
        return kept, level.game

    def test_a_hidden_permit_changes_nothing_until_the_verdict(self):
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

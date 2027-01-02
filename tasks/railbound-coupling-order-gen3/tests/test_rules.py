"""The rules on their own. No robot, no scene, no simulator."""

import unittest

from env.rules import NUMBERS, RULES, Game


def after(*events, off=()):
    game = Game(off)
    for event, facts in events:
        game.tick(1.0)
        game.happen(event, **facts)
    return game


def coupled(*cars):
    """These cars arrive, one after the other, and then the train stands still."""
    return [*(("coupled", {"car": car}) for car in cars), ("train_at_rest", {})]


GO = ("dispatched", {})


class Rules(unittest.TestCase):
    def last(self, game):
        return game.events[-1]["event"]

    def test_only_the_order_of_the_numbers_wins(self):
        for order in ((1, 2, 3), (1, 3, 2), (2, 1, 3), (2, 3, 1), (3, 1, 2), (3, 2, 1)):
            game = after(GO, *coupled(*order))
            self.assertEqual(game.completed, order == (1, 2, 3))
            self.assertEqual(self.last(game), "train_complete" if order == (1, 2, 3) else "wrong_coupling_order")
            free = after(GO, *coupled(*order), off=["coupling_order"])
            self.assertTrue(free.completed)
            self.assertEqual((game.score(), free.score()), (int(order == (1, 2, 3)), 1))

    def test_the_first_wrong_car_ends_the_round(self):
        game = after(GO, *coupled(1, 3, 2))
        self.assertEqual(game.events[-1]["wanted"], 2)
        self.assertEqual(game.benchmark(), 25.0)  # the start, and car 1
        before = len(game.events)
        game.happen("coupled", car=2)
        game.tick(1.0)
        self.assertEqual(len(game.events), before)

    def test_the_train_does_not_couple_twice(self):
        for off in ((), ("coupling_order",)):
            game = after(GO, *coupled(1, 0, 1, 2, 1, 2, 0), off=off)
            self.assertEqual((game.train, game.over), ([1, 2], False))
            self.assertTrue(after(GO, *coupled(1, 1, 2, 2, 3), off=off).completed)

    def test_eight_sub_goals_make_100_points(self):
        links = [("car_linked", {"car": car}) for car in (2, 1, 3)]
        game = after(*links, links[0], GO, *coupled(1, 2, 3))  # a link counts once
        self.assertEqual([e["sub_goals"] for e in game.events], list(range(1, 9)))
        self.assertEqual((game.benchmark(), game.score()), (100.0, 1))
        self.assertEqual(after(*links, GO, *coupled(2, 1, 3)).benchmark(), 50.0)

    def test_a_train_is_complete_only_when_it_stands(self):
        game = after(GO, *coupled(1, 2, 3)[:-1])
        self.assertFalse(game.over or game.completed)
        self.assertFalse(after(GO, *coupled(1, 2)).over)

    def test_no_more_than_twelve_pieces(self):
        most = NUMBERS["pieces"][1]
        lay = [("piece_laid", {"piece": "straight", "cell": [k % 5, k // 5], "turn": 0}) for k in range(most + 1)]
        self.assertFalse(after(*lay[:most], GO).over)
        self.assertEqual(self.last(after(*lay, GO)), "too_many_pieces")
        self.assertFalse(after(*lay, ("piece_lifted", {"piece": "straight", "cell": [0, 0]}), GO).over)
        self.assertFalse(after(*lay, GO, off=["piece_limit"]).over)

    def test_hands_off(self):
        for event, facts in (("car_touched", {"car": 1}), ("car_pushed", {"car": 1}), ("track_touched_while_running", {"piece": 3})):
            self.assertEqual(self.last(after(GO, (event, facts))), event)
            self.assertTrue(after(GO, (event, facts), *coupled(1, 2, 3), off=["hands_off"]).completed)

    def test_what_always_ends_the_round(self):
        for event, facts in (("cars_collided", {"cars": [1, 2]}), ("car_derailed", {"car": 1}), ("car_stranded", {"car": 2}), ("loose_piece", {"piece": 4})):
            for off in ((), tuple(RULES)):
                game = after(GO, (event, facts), off=off)
                self.assertTrue(game.over and not game.completed)

    def test_the_limit_of_time(self):
        game = Game()
        while not game.over:
            game.tick(0.5)
        self.assertTrue(game.timed_out)
        self.assertEqual(game.seconds, NUMBERS["longest_round"][1])

    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game([rule])
        with self.assertRaises(ValueError):
            Game(["a rule that does not exist"])
        with self.assertRaises(ValueError):
            Game().happen("an event that does not exist")


if __name__ == "__main__":
    unittest.main()

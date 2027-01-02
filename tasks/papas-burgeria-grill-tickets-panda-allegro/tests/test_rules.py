"""Unit tests for Papa's Burgeria rules. Pure stdlib, no simulator needed."""

import unittest

from env.rules import NUMBERS, Game


class Rules(unittest.TestCase):
    def _serve_valid(self, game, ticket, patty):
        topping = game.ticket_toppings[ticket]
        game.happen("patty_cooked", patty=patty, side_a_s=9.0, side_b_s=9.0)
        game.happen(
            "bell_pressed",
            ticket=ticket,
            stack_ok=True,
            patty=patty,
            topping=topping,
            cooked=True,
            burned=False,
            side_a_s=9.0,
            side_b_s=9.0,
        )

    def test_three_valid_tickets_complete_shift(self):
        game = Game()
        self._serve_valid(game, 1, "patty_1")
        self.assertFalse(game.completed)
        self.assertEqual(game.score, 1)
        self._serve_valid(game, 2, "patty_2")
        self.assertEqual(game.score, 2)
        self._serve_valid(game, 3, "patty_3")
        self.assertTrue(game.completed)
        self.assertTrue(game.over)
        self.assertEqual(game.score, 3)
        self.assertEqual(game.benchmark_score, 100.0)

    def test_undercooked_patty_rejected_with_cook_check_on(self):
        game = Game()
        game.happen(
            "bell_pressed",
            ticket=1,
            stack_ok=True,
            patty="patty_1",
            topping=game.ticket_toppings[1],
            cooked=False,
            burned=False,
            side_a_s=0.0,
            side_b_s=0.0,
        )
        self.assertEqual(game.score, 0)
        self.assertEqual(game.events[-1]["event"], "undercooked_patty_served")

    def test_undercooked_patty_accepted_with_cook_check_off(self):
        game = Game(off=["cook_check"])
        for t in (1, 2, 3):
            game.happen(
                "bell_pressed",
                ticket=t,
                stack_ok=True,
                patty=f"patty_{t}",
                topping=game.ticket_toppings[t],
                cooked=False,
                burned=False,
                side_a_s=0.0,
                side_b_s=0.0,
            )
        self.assertTrue(game.completed)
        self.assertEqual(game.score, 3)
        self.assertTrue(any(e["event"] == "cook_check_bypassed" for e in game.events))

    def test_burned_patty_loses_cooked_credit_and_is_rejected(self):
        game = Game()
        game.happen("patty_cooked", patty="patty_1", side_a_s=9.0, side_b_s=9.0)
        self.assertIn("patty_1", game.cooked_patties)
        game.happen("patty_burned", patty="patty_1", side_a_s=36.0, side_b_s=9.0)
        self.assertNotIn("patty_1", game.cooked_patties)
        game.happen(
            "bell_pressed",
            ticket=1,
            stack_ok=True,
            patty="patty_1",
            topping=game.ticket_toppings[1],
            cooked=False,
            burned=True,
        )
        self.assertEqual(game.score, 0)
        self.assertEqual(game.events[-1]["event"], "burned_patty_served")

    def test_wrong_topping_rejected(self):
        game = Game(ticket_toppings={1: "cheese", 2: "tomato", 3: "lettuce"})
        game.happen(
            "bell_pressed",
            ticket=1,
            stack_ok=True,
            patty="patty_1",
            topping="tomato",
            cooked=True,
            burned=False,
        )
        self.assertEqual(game.score, 0)
        self.assertEqual(game.events[-1]["event"], "wrong_stack_order")

    def test_deadline_ends_shift_and_blocks_later_credit(self):
        game = Game()
        game.tick(NUMBERS["order_deadline"][1])
        self.assertTrue(game.over)
        self.assertTrue(game.timed_out)
        self.assertEqual(game.events[-1]["event"], "order_deadline_expired")
        self._serve_valid(game, 1, "patty_1")
        self.assertEqual(game.score, 0)

    def test_deadline_can_be_switched_off(self):
        game = Game(off=["order_deadline"])
        game.tick(5.0 * NUMBERS["order_deadline"][1])
        self.assertFalse(game.over)
        self.assertFalse(game.timed_out)

    def test_unknown_rule_rejected(self):
        with self.assertRaises(ValueError):
            Game(off=["deadlne"])


if __name__ == "__main__":
    unittest.main()

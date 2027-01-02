import unittest

from env.rules import Game


def feed(game, t, **updates):
    inp = dict(
        bay=game.stage,
        diversion=True,
        clear=True,
        opened=True,
        raised=False,
        opening=None,
        shared=False,
        sole=False,
        rest=False,
        lost=False,
        unattended=False,
    )
    game.tick(t, **{**inp, **updates})


def offer(off=(), lane="vent"):
    game = Game(off)
    feed(game, 1, raised=True)
    feed(game, 2, opening=lane)
    return game


def finish(g, free="vent"):
    feed(g, 5, left_free=True)
    feed(g, 6, opening="scanner", shared=True)
    feed(g, 7, back=True)
    feed(g, 8, right_free=True)
    feed(g, 9, opening=free, shared=True)
    feed(g, 10, sole=True)
    feed(g, 11, rest=True)


class Rules(unittest.TestCase):
    def test_early_delivery_does_not_complete(self):
        g = offer()
        feed(g, 3, opening="vent", shared=True)
        feed(g, 4, sole=True)
        feed(g, 5, rest=True)
        self.assertFalse(g.completed)
        self.assertIn("no_handoff", [e["event"] for e in g.events])

    def test_check_must_be_empty_and_first(self):
        g = offer()
        feed(g, 3, opening="vent", shared=True)
        feed(g, 4, sole=True)
        feed(g, 5, opening="scanner", shared=True)
        self.assertEqual(g.events[-2]["event"], "inspection_block")

    def test_guarded_cell_rejected_even_without_first_scanner(self):
        g = offer(("scanner",))
        feed(g, 3, opening="vent", shared=True)
        feed(g, 4, sole=True)
        finish(g, "scanner")
        self.assertFalse(g.completed)
        self.assertTrue(g.alarm)
        self.assertEqual(g.events[-2]["event"], "shakedown")

    def test_grille_blocks_transfer_even_with_clear_bin(self):
        g = Game()
        feed(g, 1, raised=True, opened=False)
        feed(g, 2, opening="vent", opened=False)
        self.assertTrue(g.over)
        self.assertNotIn("presented", g.marks)

    def test_visible_pickup_and_wrong_station_fail(self):
        g = Game()
        feed(g, 1, raised=True, diversion=False)
        self.assertTrue(g.alarm)
        g = offer()
        feed(g, 3, opening="vent", shared=True)
        feed(g, 4, sole=True)
        feed(g, 5, left_free=True, bay=1)
        feed(g, 6, opening="scanner", shared=True, bay=0)
        self.assertEqual(g.events[-2]["event"], "wrong_station")

    def test_direct(self):
        game = offer()
        feed(game, 3, opening="vent", shared=True)
        feed(game, 4, sole=True)
        self.assertFalse(game.over)
        finish(game)
        self.assertTrue(game.completed)
        self.assertEqual(game.score, 12)

    def test_sensor_ablation_changes_no_other_condition(self):
        self.assertTrue(offer(lane="scanner").alarm)
        g = offer(("scanner",), "scanner")
        self.assertFalse(g.over)
        feed(g, 3, opening="scanner", shared=True)
        feed(g, 4, sole=True)
        finish(g)
        self.assertTrue(g.completed)

    def test_deposit_alone_is_insufficient(self):
        for relaxed in (False, True):
            g = offer(("handoff",) if relaxed else ())
            feed(g, 3, unattended=True, opening="vent")
            feed(g, 4, sole=True)
            finish(g)
            self.assertEqual(g.completed, relaxed)
            self.assertEqual(g.score, 11 if relaxed else 3)
            self.assertEqual(
                any(e["event"] == "no_handoff" for e in g.events), not relaxed
            )

    def test_no_credit_for_touch_before_offer(self):
        g = Game()
        feed(g, 1, shared=True, opening="vent")
        feed(g, 2, sole=True)
        feed(g, 3, rest=True)
        self.assertEqual(g.score, 1)
        self.assertFalse(g.completed)

    def test_no_retroactive_overlap_after_sill_rest(self):
        g = offer()
        feed(g, 3, unattended=True, opening="vent")
        feed(g, 4, shared=True, opening="vent")
        self.assertNotIn("shared_grip", g.marks)

    def test_boundaries_and_freeze(self):
        for inputs in (dict(opening="outside"), dict(lost=True)):
            g = offer()
            feed(g, 3, **inputs)
            feed(g, 4, rest=True)
            self.assertTrue(g.over)
            self.assertFalse(g.completed)
            self.assertEqual(g.seconds, 3)

    def test_watchdog_and_unknown_rule(self):
        g = Game()
        feed(g, 119.99, clear=False)
        self.assertFalse(g.over)
        feed(g, 119.9999999999)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.score, 0)
        with self.assertRaises(ValueError):
            Game(("invented",))

    def test_dropping_after_overlap_still_breaks_handoff(self):
        g = offer()
        feed(g, 3, opening="vent", shared=True)
        feed(g, 4, opening="vent", unattended=True)
        feed(g, 5, sole=True)
        feed(g, 6, rest=True)
        self.assertFalse(g.completed)
        self.assertEqual(g.events[-2]["event"], "no_handoff")

"""Rules are ordinary Python; these tests need neither MuJoCo nor a renderer."""
import unittest

from env.rules import Game, HZ, IMPLANT_SPEED_LIMIT, SOCKETS, WASTE, initial_reserve


class Rules(unittest.TestCase):
    def game(self, off=()):
        g = Game(0, off)
        g.lock_retractor(0.09)
        return g

    def extract_and_dispose_both(self, g):
        for name in ("failed_liver", "failed_kidney"):
            self.assertTrue(g.extract(name))
            self.assertTrue(g.dispose(name))

    def test_retractor_locks_once_and_survives_release(self):
        g = Game(0)
        self.assertFalse(g.retractor_locked)
        self.assertFalse(g.lock_retractor(0.084))
        self.assertTrue(g.lock_retractor(0.085))
        self.assertTrue(g.retractor_locked)
        self.assertFalse(g.lock_retractor(0.10))  # only the first crossing is an event
        self.assertEqual(sum(e["event"] == "retractor_locked" for e in g.events), 1)

    def test_failed_organ_is_credited_on_removal_and_delivery(self):
        g = self.game()
        self.assertFalse(g.extract("donor_liver"), "a healthy donor is not a failed organ")
        self.assertTrue(g.extract("failed_liver"))
        self.assertEqual(g.source_score, 0.0)
        self.assertTrue(g.dispose("failed_liver"))
        self.assertEqual(g.disposed, {"failed_liver"})
        self.assertTrue(g.completed is False)

    def test_retraction_is_what_keeps_extraction_from_bleeding(self):
        g = self.game()
        before = g.reserve
        g.extract("failed_liver")
        self.assertEqual(g.reserve, before)
        g2 = Game(0)
        g2.extract("failed_liver")
        self.assertEqual(g2.reserve, initial_reserve(0) - 55.0)
        self.assertEqual(g2.events[-1]["event"], "bleeding")

    def test_without_retraction_the_second_extraction_is_fatal(self):
        g = Game(0)
        g.extract("failed_liver")
        self.assertFalse(g.dead)
        g.dispose("failed_liver")
        g.extract("failed_kidney")
        self.assertTrue(g.dead)
        self.assertFalse(g.completed)
        self.assertEqual(g.events[-1]["event"], "exsanguination")

    def test_bleeding_switch_permits_the_omitted_clamp_control(self):
        g = Game(0, ("bleeding",))
        self.extract_and_dispose_both(g)
        self.assertEqual(g.reserve, g.start_reserve)
        self.assertFalse(g.dead)
        for anatomy in ("liver", "kidney"):
            name = "donor_" + anatomy
            self.assertTrue(g.seat(name, SOCKETS[anatomy], 0.2))
        self.assertTrue(g.completed)
        self.assertEqual(g.source_score, 100.0)

    def test_wrong_socket_is_not_an_implant(self):
        g = self.game()
        self.extract_and_dispose_both(g)
        self.assertFalse(g.seat("donor_liver", SOCKETS["kidney"], 0.1))
        self.assertEqual(g.seated, set())

    def test_fast_uncontrolled_drop_is_refused_but_counted(self):
        g = self.game()
        self.extract_and_dispose_both(g)
        self.assertFalse(g.seat("donor_liver", SOCKETS["liver"], IMPLANT_SPEED_LIMIT + 0.01))
        self.assertEqual(g.rejected, {"donor_liver"})
        self.assertEqual(g.events[-1]["event"], "uncontrolled_insertion")
        self.assertFalse(g.completed)

    def test_guardless_drop_is_accepted_for_ablation(self):
        g = self.game(("placement_guard",))
        self.extract_and_dispose_both(g)
        self.assertTrue(g.seat("donor_liver", SOCKETS["liver"], 2.0))
        self.assertEqual(g.events[-1]["event"], "donor_implanted")

    def test_only_two_good_implants_finish_the_operation(self):
        g = self.game()
        self.extract_and_dispose_both(g)
        g.seat("donor_kidney", SOCKETS["kidney"], 0.1)
        self.assertFalse(g.completed)
        self.assertEqual(g.source_score, 50.0)
        g.seat("donor_liver", SOCKETS["liver"], 0.1)
        self.assertTrue(g.completed)
        self.assertEqual(g.source_score, 100.0)
        self.assertEqual([e["event"] for e in g.events[-2:]], ["donor_implanted", "completed"])

    def test_failed_extraction_is_not_counted_twice(self):
        g = self.game()
        self.assertTrue(g.extract("failed_liver"))
        self.assertFalse(g.extract("failed_liver"))
        self.assertTrue(g.extract("failed_kidney"))
        self.assertFalse(g.extract("failed_kidney"))
        self.assertEqual(len(g.extracted), 2)

    def test_administrative_timeout_is_not_a_game_clock(self):
        g = self.game()
        g.tick = round(180.0 * HZ)
        g.finish_step()
        self.assertTrue(g.timed_out)
        self.assertFalse(g.dead)
        self.assertEqual(g.events[-1]["event"], "administrative_timeout")

    def test_all_reported_seeds_have_a_defined_reserve(self):
        values = [initial_reserve(s) for s in range(16)]
        self.assertEqual(len(values), 16)
        self.assertTrue(all(95.0 <= v <= 100.0 for v in values))
        self.assertGreater(len(set(values)), 1)


if __name__ == "__main__":
    unittest.main()

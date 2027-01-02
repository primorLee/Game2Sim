"""Adversarial rule-state tests, independent of MuJoCo.

These tests deliberately replay invalid orders, repeated events, terminal states
and seeded random command streams.  They check the pure scoring/rule layer;
they do not claim that a physical policy can perform the hypothetical actions.
"""
import random
import unittest

from env.rules import (
    ADMIN_LIMIT_S, DONORS, FAILED, HZ, IMPLANT_SPEED_LIMIT, ORGANS,
    RETRACTOR_LOCK_M, SEAT_RADIUS, SOCKETS, Game, initial_reserve,
)


class RuleAdversarial(unittest.TestCase):
    def ready_game(self, off=()):
        g = Game(3, off)
        g.lock_retractor(RETRACTOR_LOCK_M)
        for name in FAILED:
            self.assertTrue(g.extract(name))
            self.assertTrue(g.dispose(name))
        return g

    def test_disposal_before_extraction_is_rejected_without_state_change(self):
        g = Game(0)
        self.assertFalse(g.dispose("failed_liver"))
        self.assertFalse(g.dispose("donor_liver"))
        self.assertFalse(g.dispose("not_an_organ"))
        self.assertEqual(g.disposed, set())
        self.assertEqual(g.events, [])

    def test_each_donor_accepts_only_its_matching_anatomy(self):
        for organ, anatomy in DONORS.items():
            other = "kidney" if anatomy == "liver" else "liver"
            g = self.ready_game()
            self.assertFalse(g.seat(organ, SOCKETS[other], 0.1))
            self.assertNotIn(organ, g.seated)
            self.assertTrue(g.seat(organ, SOCKETS[anatomy], 0.1))
            self.assertIn(organ, g.seated)

    def test_speed_guard_boundary_is_inclusive_and_one_sided(self):
        g = self.ready_game()
        self.assertTrue(g.seat("donor_liver", SOCKETS["liver"], IMPLANT_SPEED_LIMIT))
        g2 = self.ready_game()
        self.assertFalse(g2.seat("donor_kidney", SOCKETS["kidney"], IMPLANT_SPEED_LIMIT + 1e-6))
        self.assertEqual(g2.rejected, {"donor_kidney"})
        self.assertEqual(g2.events[-1]["event"], "uncontrolled_insertion")

    def test_seat_radius_boundary_is_inclusive(self):
        x, y = SOCKETS["liver"]
        g = self.ready_game()
        # IEEE-754 keeps the inclusive boundary exact only for dyadic offsets.
        edge = x + SEAT_RADIUS - 1e-6
        g.seat("donor_liver", (x, y), 0.2)
        self.assertIn("donor_liver", g.seated)
        g2 = self.ready_game()
        self.assertTrue(g2.seat("donor_liver", (edge, y), 0.2))
        g3 = self.ready_game()
        self.assertFalse(g3.seat("donor_liver", (x + SEAT_RADIUS + 1e-6, y), 0.2))

    def test_repeated_rejection_records_a_single_prohibited_event(self):
        g = self.ready_game()
        for _ in range(8):
            g.seat("donor_kidney", SOCKETS["kidney"], IMPLANT_SPEED_LIMIT + 1.0)
        self.assertEqual(sum(e["event"] == "uncontrolled_insertion" for e in g.events), 1)
        self.assertEqual(g.rejected, {"donor_kidney"})
        self.assertEqual(g.source_score, 0.0)

    def test_death_is_terminal_and_late_actions_cannot_restore_points(self):
        g = Game(0)
        g.extract("failed_liver")
        g.extract("failed_kidney")
        self.assertTrue(g.dead)
        reserve = g.reserve
        self.assertFalse(g.seat("donor_liver", SOCKETS["liver"], 0.1))
        self.assertFalse(g.dispose("failed_liver"))
        g.bleed(1.0, "late_probe")
        self.assertEqual(g.reserve, reserve)
        self.assertEqual(g.source_score, 0.0)
        self.assertFalse(g.completed)

    def test_bleeding_switch_is_the_only_reason_the_second_extraction_survives(self):
        ordinary = Game(0)
        exempt = Game(0, ("bleeding",))
        for g in (ordinary, exempt):
            g.extract("failed_liver")
            g.extract("failed_kidney")
        self.assertTrue(ordinary.dead)
        self.assertFalse(exempt.dead)
        self.assertEqual(exempt.reserve, exempt.start_reserve)
        self.assertEqual(exempt.events[-1]["event"], "failed_organ_extracted")

    def test_admin_timeout_is_terminal_and_not_overwritten_by_completion(self):
        g = self.ready_game()
        g.tick = round(ADMIN_LIMIT_S * HZ)
        g.finish_step()
        self.assertTrue(g.timed_out)
        for organ, anatomy in DONORS.items():
            g.seat(organ, SOCKETS[anatomy], 0.1)
        g.finish_if_done()
        self.assertFalse(g.completed)
        self.assertEqual(sum(e["event"] == "administrative_timeout" for e in g.events), 1)

    def test_event_clock_stays_monotonic_and_fields_are_plain_numbers(self):
        g = self.ready_game()
        g.tick = 17
        g.seat("donor_liver", SOCKETS["liver"], 0.123456)
        g.tick = 29
        g.seat("donor_kidney", SOCKETS["kidney"], 0.2)
        stamps = [e["t"] for e in g.events]
        self.assertEqual(stamps, sorted(stamps))
        self.assertEqual(g.seconds, 0.29)
        implanted = [e for e in g.events if e["event"] == "donor_implanted"]
        self.assertEqual([e["impact_speed"] for e in implanted], [0.123, 0.2])
        self.assertEqual(g.events[-1]["event"], "completed")
        self.assertEqual(g.events[-1]["score"], 100.0)

    def test_every_seed_has_bounded_reserve_and_plain_scoring(self):
        for seed in range(160):
            self.assertEqual(initial_reserve(seed), 95.0 + (seed * 7) % 6)
            g = Game(seed)
            self.assertTrue(95.0 <= g.reserve <= 100.0)
            self.assertIn(g.source_score, (0.0, 50.0, 100.0))
            self.assertEqual(set(g.rules_off), set())

    def test_seeded_adversarial_streams_preserve_invariants(self):
        """64 deterministic command streams, including out-of-order and duplicate calls."""
        actions = ("lock", "extract", "dispose", "seat", "wrong_socket", "drop", "bleed", "tick", "off")
        for seed in range(64):
            rng = random.Random(20270101 + seed)
            rules = ("bleeding",) if seed % 5 == 0 else ()
            g = Game(seed % 16, rules)
            for _ in range(60):
                action = rng.choice(actions)
                organ = rng.choice(ORGANS)
                if action == "lock":
                    g.lock_retractor(rng.choice((0.0, 0.04, RETRACTOR_LOCK_M, 0.10)))
                elif action == "extract":
                    g.extract(organ)
                elif action == "dispose":
                    g.dispose(organ)
                elif action == "seat":
                    anatomy = DONORS.get(organ, rng.choice(tuple(DONORS.values())))
                    g.seat(organ, SOCKETS[anatomy], rng.choice((0.0, 0.2, IMPLANT_SPEED_LIMIT, 2.0)))
                elif action == "wrong_socket":
                    g.seat(organ, (9.0, 9.0), 0.1)
                elif action == "drop":
                    g.seat(organ, SOCKETS.get(DONORS.get(organ, "liver")), 4.0)
                elif action == "bleed":
                    g.bleed(rng.choice((0.0, 1.0, 25.0)), "probe")
                elif action == "tick":
                    g.tick = min(g.tick + rng.randrange(1, 500), round(ADMIN_LIMIT_S * HZ))
                    g.finish_step()
                else:
                    self.assertTrue(g.off("bleeding") == ("bleeding" in rules))
                # State and score invariants after every single operation.
                self.assertTrue(0.0 <= g.reserve <= g.start_reserve)
                self.assertTrue(g.disposed <= g.extracted <= set(FAILED))
                self.assertTrue(g.seated <= set(DONORS))
                self.assertIn(g.source_score, (0.0, 50.0, 100.0))
                if g.dead:
                    self.assertEqual(g.reserve, 0.0)
                    self.assertEqual(g.source_score, 0.0)
                    self.assertTrue(g.over)
                if g.completed:
                    self.assertFalse(g.dead)
                    self.assertFalse(g.timed_out)
                    self.assertEqual(g.disposed, set(FAILED))
                    self.assertEqual(g.seated, set(DONORS))
                    self.assertEqual(g.source_score, 100.0)
                    self.assertTrue(g.over)

    def test_completed_game_is_immutable_under_late_commands(self):
        g = self.ready_game()
        for organ, anatomy in DONORS.items():
            self.assertTrue(g.seat(organ, SOCKETS[anatomy], 0.1))
        self.assertTrue(g.completed)
        events = len(g.events)
        reserve = g.reserve
        self.assertFalse(g.lock_retractor(0.2))
        self.assertFalse(g.extract("failed_liver"))
        self.assertFalse(g.dispose("failed_liver"))
        self.assertFalse(g.seat("donor_liver", SOCKETS["liver"], 0.1))
        g.bleed(99.0, "late_probe")
        self.assertEqual(len(g.events), events)
        self.assertEqual(g.reserve, reserve)
        self.assertEqual(g.source_score, 100.0)

    def test_timed_out_game_rejects_late_progress(self):
        g = Game(0)
        g.tick = round(ADMIN_LIMIT_S * HZ)
        g.finish_step()
        self.assertTrue(g.timed_out)
        events = len(g.events)
        self.assertFalse(g.lock_retractor(0.2))
        self.assertFalse(g.extract("failed_liver"))
        self.assertFalse(g.seat("donor_liver", SOCKETS["liver"], 0.1))
        g.bleed(5.0, "late_probe")
        self.assertEqual(len(g.events), events)
        self.assertEqual(g.source_score, 0.0)

    def test_a_fresh_game_never_leaks_mutable_state(self):
        first, second = Game(7), Game(7)
        first.extract("failed_liver")
        first.seat("donor_liver", SOCKETS["liver"], 0.1)
        first.rules_off.add("bleeding")
        self.assertEqual(second.extracted, set())
        self.assertEqual(second.seated, set())
        self.assertEqual(second.rules_off, set())
        self.assertEqual(second.events, [])


if __name__ == "__main__":
    unittest.main()

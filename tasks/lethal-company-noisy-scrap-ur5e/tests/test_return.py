"""Cross-check economic outcomes separately from physical cargo identities."""

from importlib.util import find_spec
from unittest import TestCase, skipUnless

from env.rules import DEADLINE, Game


class ValueAndLoss(TestCase):
    def test_all_manifests_and_reloads(self):
        # Known values by rack position. Do not use the scorer as the oracle.
        credits = (30, 60, 36, 57, 57)
        for mask in range(32):
            game = Game()
            want = {i for i in range(5) if mask & (1 << i)}
            for i in reversed(sorted(want)):
                game.cargo(i, True)
                game.cargo(i, True)
            value = sum(credits[i] for i in want)
            self.assertEqual(game.aboard, want)
            self.assertEqual(game.score, value)
            self.assertEqual(game.benchmark, value / 3)
            self.assertEqual(game.full, mask == 31)
            for i in sorted(want):
                game.cargo(i, False)
                self.assertEqual(game.score, value - credits[i])
                game.cargo(i, True)
                self.assertEqual(game.score, value)
            self.assertFalse(any(e["event"] == "duplicate_credit" for e in game.events))

    def test_capture_wipes_value_preserves_physical_manifest(self):
        game = Game()
        for i in (0, 2, 4):
            game.cargo(i, True)
        self.assertEqual(game.score, 123)
        game.sealed = True
        game.step(DEADLINE, contact=True, pushed=True, robot_aboard=True)
        game.cargo(1, True)
        self.assertEqual(game.aboard, {0, 2, 4})
        self.assertEqual((game.score, game.benchmark), (0, 0))
        end = game.events[-1]
        self.assertEqual(
            (end["event"], end["score"], end["lost_value"], end["cargo"]),
            ("captured", 0, 123, 3),
        )
        self.assertEqual(end["manifest"], [0, 2, 4])
        self.assertFalse(game.completed or game.timed_out)

    def test_departure_clock_depends_on_robot_location(self):
        for aboard in (False, True):
            game = Game()
            for i in (0, 1, 2, 3):
                game.cargo(i, True)
            game.step(DEADLINE, pushed=True, robot_aboard=aboard)
            self.assertEqual(game.score, 183 if aboard else 0)
            self.assertEqual(game.benchmark, 61 if aboard else 0)
            self.assertEqual(game.events[-1]["lost_value"], 0 if aboard else 183)
            self.assertTrue(game.timed_out)
            self.assertFalse(game.completed)
        game = Game(("departure",))
        game.cargo(2, True)
        game.step(300)
        self.assertTrue(game.timed_out)
        self.assertEqual(
            (game.events[-1]["event"], game.score), ("watchdog_timeout", 36)
        )

    def test_departure_requires_a_push_strictly_before_deadline(self):
        for offset, expected in ((-0.002, True), (0.0, False), (0.002, False)):
            game = Game()
            for item in range(5):
                game.cargo(item, True)
            game.sealed = True
            game.step(DEADLINE + offset, pushed=True, robot_aboard=True)
            self.assertEqual(game.completed, expected)
            self.assertEqual(game.timed_out, not expected)
            self.assertEqual(game.benchmark, 100 if expected else 80)

    def test_completion_bonus_only_after_push(self):
        game = Game()
        for i in range(5):
            game.cargo(i, True)
        game.sealed = True
        self.assertEqual((game.score, game.benchmark), (240, 80))
        game.step(130, robot_aboard=True)
        self.assertFalse(game.over)
        game.step(130.1, robot_aboard=True, pushed=True)
        self.assertEqual((game.score, game.benchmark), (240, 100))
        self.assertTrue(game.completed)


@skipUnless(find_spec("mujoco"), "needs MuJoCo")
class DepartureLever(TestCase):
    def setUp(self):
        from env.sim import Simulation, Tools
        from env.trial import layout

        self.s = Simulation(layout(0), Game())
        self.addCleanup(self.s.close)
        self.tools = Tools(self.s)

    def test_push_requires_sustained_forward_contact(self):
        import mujoco as mj

        s = self.s
        self.assertEqual(s.m.joint("lever").type[0], mj.mjtJoint.mjJNT_HINGE)
        self.tools.drive(0, 4.4)
        contact = []
        observe = s._observe

        def sample():
            # Independently orient each contact normal toward the bar.
            valid = False
            for c in s.d.contact:
                a, b = map(int, c.geom)
                if s.lever_knob not in (a, b):
                    continue
                other = a if b == s.lever_knob else b
                body = s.m.body(int(s.m.geom_bodyid[other])).name
                if body not in ("left_finger", "right_finger"):
                    continue
                dx = c.frame[0] if b == s.lever_knob else -c.frame[0]
                if dx >= 0.70:
                    valid = True
            contact.append((s.d.time, s.lever[0], valid))
            observe()

        s._observe = sample
        self.tools.push()
        self.assertEqual(
            [e["event"] for e in s.game.events[-2:]], ["push", "door_open"]
        )
        self.assertFalse(s.game.completed)
        self.assertTrue(all(a >= 0.425 and valid for _, a, valid in contact[-16:]))
        self.assertAlmostEqual(contact[-1][0] - contact[-16][0], 0.030, places=6)
        self.assertLess(max(a for _, a, _ in contact), 0.52)

    def test_angle_alone_or_missed_push_does_not_depart(self):
        import mujoco as mj

        s = self.s
        # Detector-only fixture. No state writes during an actual rollout.
        s.lever[0] = 0.49
        for t in (0, 0.02, 0.04, 0.06):
            s.d.time = t
            mj.mj_forward(s.m, s.d)
            s._observe()
        self.assertFalse(s.game.over)
        self.assertNotIn("push", [e["event"] for e in s.game.events])

    def test_a_miss_allows_recovery(self):
        self.tools.drive(-0.12, 4.4)
        self.tools.push()
        self.assertFalse(self.s.game.over)
        self.assertLess(abs(self.s.lever[0]), 0.01)
        self.tools.drive(0, 4.4)
        self.tools.push()
        events = [e["event"] for e in self.s.game.events]
        self.assertEqual(events.count("push_attempt"), 2)
        self.assertEqual(events.count("push"), 1)
        self.assertEqual(events[-1], "door_open")

    def test_vertical_press_is_not_a_lever_push(self):
        self.tools.drive(0, 4.40)
        self.tools.press()
        self.assertFalse(self.s.game.over)
        self.assertNotIn("push", [e["event"] for e in self.s.game.events])

    def test_button_reaches_switch_without_bottoming_out(self):
        self.tools.drive(0, 4.22)
        depth = []
        observe = self.s._observe

        def sample():
            observe()
            depth.append(self.s.plunger[0])

        self.s._observe = sample
        self.tools.press()
        self.assertIn("early_press", [e["event"] for e in self.s.game.events])
        self.assertGreater(max(depth), 0.008)
        self.assertLess(max(depth), 0.030)
        self.assertFalse(self.s.game.sealed)

    def test_panel_digits_and_public_score_are_consistent(self):
        from env.appearance import show_status
        from unittest.mock import patch

        m = self.s.m
        before = self.s.d.qpos.copy()
        # The independent fixture exercises the lights without advancing physics.
        for target, text in [
            (0, "000"),
            (30, "030"),
            (90, "090"),
            (126, "126"),
            (183, "183"),
            (240, "240"),
        ]:
            count = [0, 30, 90, 126, 183, 240].index(target)
            show_status(m, count, target, count == 5)

            def lit(name, color):
                return m.geom_matid[m.geom(name).id] == m.material(color).id

            digits = []
            decode = {
                "abcdef": 0,
                "bc": 1,
                "abdeg": 2,
                "abcdg": 3,
                "bcfg": 4,
                "acdfg": 5,
                "acdefg": 6,
                "abc": 7,
                "abcdefg": 8,
                "abcdfg": 9,
            }
            for i in range(3):
                pattern = "".join(
                    c for c in "abcdefg" if lit(f"digit{i}_{c}", "amberled")
                )
                digits.append(str(decode[pattern]))
            self.assertEqual("".join(digits), text)
            self.assertEqual(sum(lit(f"load{i}", "greenled") for i in range(5)), count)
            self.assertEqual(
                sum(lit(f"latch{i}", "greenled") for i in range(3)),
                3 if count == 5 else 0,
            )
        self.assertTrue((before == self.s.d.qpos).all())
        g = self.s.game
        g.cargo(0, True)
        g.cargo(1, True)
        with patch.object(self.s, "picture", return_value=None):
            state = self.tools.observe()
        self.assertEqual((state["cargo"], state["value"]), (2, 90))

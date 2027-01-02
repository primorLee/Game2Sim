"""The rules on their own. No robot, no scene, no simulator. One test per rule of RULES.md."""

import unittest

from env.rules import RULES, Game, wire_to_cut

MODULES = [{"colors": ["red", "blue", "red", "white"]}, {"colors": ["blue", "white", "white"]},
           {"colors": ["blue", "blue", "white", "white", "black"]}, {"colors": ["red", "blue", "white", "black", "blue", "white"]},
           {"colors": ["yellow", "yellow", "red"]}]


def pull(g, module, wire):
    g.happen("wire_pulled", module=module, wire=wire)


class Wires(unittest.TestCase):
    def test_three_wires(self):
        self.assertEqual(wire_to_cut(["blue", "white", "blue"], False), 1)            # W3.1 no red: the second
        self.assertEqual(wire_to_cut(["red", "blue", "white"], False), 2)             # W3.2 last is white: the last
        self.assertEqual(wire_to_cut(["blue", "blue", "red"], False), 1)              # W3.3 more than one blue: the last blue
        self.assertEqual(wire_to_cut(["red", "yellow", "black"], False), 2)           # W3.4 the last

    def test_four_wires(self):
        self.assertEqual(wire_to_cut(["red", "blue", "red", "white"], True), 2)       # W4.1 two reds and odd: the last red
        self.assertEqual(wire_to_cut(["red", "blue", "red", "white"], False), 0)      # even: W4.3 one blue: the first
        self.assertEqual(wire_to_cut(["blue", "white", "blue", "yellow"], False), 0)  # W4.2 last yellow, no red: the first
        self.assertEqual(wire_to_cut(["yellow", "white", "yellow", "red"], False), 3)  # W4.4 more than one yellow: the last
        self.assertEqual(wire_to_cut(["red", "white", "black", "black"], False), 1)   # W4.5 the second

    def test_five_wires(self):
        self.assertEqual(wire_to_cut(["blue", "blue", "white", "white", "black"], True), 3)   # W5.1 last black and odd: the fourth
        self.assertEqual(wire_to_cut(["red", "yellow", "yellow", "white", "black"], False), 0)  # W5.2 one red, >1 yellow: the first
        self.assertEqual(wire_to_cut(["blue", "blue", "white", "white", "red"], False), 1)    # W5.3 no black: the second
        self.assertEqual(wire_to_cut(["blue", "blue", "white", "white", "black"], False), 0)  # W5.4 the first

    def test_six_wires(self):
        self.assertEqual(wire_to_cut(["red", "blue", "white", "black", "blue", "white"], True), 2)     # W6.1 no yellow and odd: the third
        self.assertEqual(wire_to_cut(["yellow", "white", "white", "red", "blue", "blue"], False), 3)   # W6.2 one yellow, >1 white: the fourth
        self.assertEqual(wire_to_cut(["blue", "blue", "white", "black", "blue", "yellow"], False), 5)  # W6.3 no red: the last
        self.assertEqual(wire_to_cut(["red", "blue", "white", "black", "blue", "white"], False), 3)    # W6.4 the fourth

    def test_a_module_has_three_to_six_wires(self):
        with self.assertRaises(ValueError):
            wire_to_cut(["red", "red"], False)


class Bomb(unittest.TestCase):
    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game("AB12C3", MODULES, off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game("AB12C3", MODULES, off=["a rule that does not exist"])

    def test_the_right_wires_defuse_the_bomb(self):
        g = Game("AB12C3", MODULES)
        for k, w in enumerate(g.answer):
            pull(g, k + 1, w + 1)
        self.assertTrue(g.completed)
        self.assertEqual(g.score, 5)
        self.assertEqual(g.strikes, 0)

    def test_the_serial_clause_changes_the_answer(self):
        odd, even = Game("AB12C3", MODULES), Game("AB12C4", MODULES)
        self.assertEqual(odd.answer[0], 2)
        self.assertEqual(even.answer[0], 0)
        off = Game("AB12C3", MODULES, off=["serial_clause"])
        self.assertEqual(off.answer, even.answer)

    def test_a_wrong_wire_is_a_strike_and_the_module_stays_armed(self):
        g = Game("AB12C3", MODULES)
        pull(g, 1, 1)
        self.assertEqual(g.strikes, 1)
        self.assertFalse(g.disarmed[0])
        self.assertIn("wrong_wire_cut", [e["event"] for e in g.events])
        pull(g, 1, 3)
        self.assertTrue(g.disarmed[0])

    def test_the_third_strike_explodes_the_bomb(self):
        g = Game("AB12C3", MODULES)
        for wire in (1, 2, 4):
            pull(g, 1, wire)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertEqual(g.reason, "exploded")

    def test_strike_limit_off(self):
        g = Game("AB12C3", MODULES, off=["strike_limit"])
        for wire in (1, 2, 4):
            pull(g, 1, wire)
        self.assertFalse(g.over)
        self.assertEqual(g.strikes, 3)

    def test_a_wire_of_a_disarmed_module_does_nothing(self):
        g = Game("AB12C3", MODULES)
        pull(g, 1, 3)
        pull(g, 1, 1)
        self.assertEqual(g.strikes, 0)
        self.assertEqual(g.score, 1)

    def test_a_wire_counts_once(self):
        g = Game("AB12C3", MODULES)
        pull(g, 1, 1)
        pull(g, 1, 1)
        self.assertEqual(g.strikes, 1)

    def test_the_countdown_explodes_the_bomb(self):
        g = Game("AB12C3", MODULES)
        for _ in range(30001):
            g.tick(0.01)
        self.assertTrue(g.over and g.timed_out)
        self.assertEqual(g.reason, "exploded_timer")
        off = Game("AB12C3", MODULES, off=["countdown"])
        for _ in range(30001):
            off.tick(0.01)
        self.assertFalse(off.over)

    def test_the_serial_is_read_once(self):
        g = Game("AB12C3", MODULES)
        g.happen("serial_read")
        g.happen("serial_read")
        self.assertEqual([e["event"] for e in g.events], ["serial_read"])


if __name__ == "__main__":
    unittest.main()

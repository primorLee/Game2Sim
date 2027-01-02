"""The three pages of the manual, line by line. Each example stands for one sentence of the page."""

import unittest

from env.manual import MEMORY, answers, button_is_held, key_of_the_digit, looks_back, right_key, wire_to_cut

R, B, Y, W, K = "red", "blue", "yellow", "white", "black"


class Wires(unittest.TestCase):
    def check(self, cases):
        for colors, serial, wire in cases:
            self.assertEqual(wire_to_cut(list(colors), serial), wire, (colors, serial))

    def test_three(self):
        self.check([((B, W, K), "A1", 2), ((R, B, W), "A1", 3), ((R, B, B), "A1", 3), ((B, B, R), "A1", 2), ((R, B, K), "A1", 3)])

    def test_four(self):
        self.check([((R, R, B, K), "A3", 2), ((R, R, K, K), "A2", 2), ((B, B, W, Y), "A2", 1), ((R, B, W, K), "A2", 1), ((R, Y, Y, K), "A2", 4), ((R, K, K, K), "A2", 2), ((R, K, W, R), "A5", 4)])

    def test_five(self):
        self.check([((R, B, W, W, K), "A3", 4), ((R, Y, Y, W, K), "A2", 1), ((R, R, W, B, B), "A3", 2), ((R, K, W, B, B), "A3", 1), ((R, B, W, W, K), "A2", 1)])

    def test_six(self):
        self.check([((R, B, W, K, K, B), "A3", 3), ((Y, W, W, K, K, B), "A2", 4), ((B, B, W, K, K, B), "A2", 6), ((R, B, W, K, K, B), "A2", 4), ((Y, Y, W, K, K, B), "A3", 6)])


class Button(unittest.TestCase):
    def test_every_line(self):
        for color, word, batteries, lit, held in [
                ("blue", "ABORT", 3, ["FRK"], True), ("blue", "DETONATE", 2, [], False), ("blue", "DETONATE", 1, [], True), ("white", "PRESS", 3, ["CAR", "FRK"], True), ("white", "PRESS", 3, ["FRK"], False),
                ("yellow", "HOLD", 3, ["FRK"], False), ("yellow", "HOLD", 2, ["FRK"], True), ("red", "HOLD", 0, [], False), ("red", "ABORT", 0, [], True), ("blue", "HOLD", 0, [], True)]:
            self.assertEqual(button_is_held(color, word, batteries, lit), held, (color, word, batteries, lit))


class Memory(unittest.TestCase):
    def test_table_is_complete(self):
        self.assertEqual({k: sorted(row) for k, row in MEMORY.items()}, {k: [1, 2, 3, 4] for k in range(1, 6)})
        for stage, row in MEMORY.items():
            for how, number in row.values():
                self.assertTrue(1 <= number <= 4 and (not how.endswith(" of") or number < stage))

    def test_one_bomb_by_hand(self):
        rows = [(3, [1, 4, 2, 3]), (2, [1, 3, 4, 2]), (2, [3, 4, 2, 1]), (3, [3, 1, 2, 4]), (3, [1, 4, 3, 2])]
        views = [{"stage": k, "display": d, "labels": labels} for k, (d, labels) in enumerate(rows, 1)]
        # position 3 (label 2); position as in 1: 3 (label 4); label as in 1: 2, so position 3; position as in 2: 3 (label 2); label as in 4: 2, so position 4
        self.assertEqual(answers(views), [3, 3, 3, 3, 4])

    def test_the_manual_never_asks_for_the_digit_itself(self):
        view = {"stage": 2, "display": 1, "labels": [2, 1, 4, 3]}
        self.assertFalse(looks_back(view))
        self.assertEqual((right_key(view, {}), key_of_the_digit(view)), (3, 2))


if __name__ == "__main__":
    unittest.main()

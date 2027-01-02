"""The words on a video have to be true, and to belong to the same moment as its picture. Draws nothing. Needs numpy, and Pillow for the second half."""

import math
import unittest
from importlib.util import find_spec
from unittest import mock

from env import layout as lay
from env.rules import Game
from env.track import order_of

SEEDS = (0, 1, 2, 3, 300, 301, 302, 303)


def played(seed, in_order):
    """A round by the rules alone: the events, and the rows that a film needs. A piece is laid every 2 s, and a car takes 0.8 s for a cell."""
    import numpy as np

    plan = lay.layout_of(seed)
    layout, game, laid, linked = lay.solve(plan, in_order), Game(), {}, set()

    def happen(second, event, **facts):
        game.seconds = round(second, 3)
        game.happen(event, **facts)

    now = 0.0
    for cell, (piece, turn) in layout.items():
        now += 2.0
        laid[cell] = piece, turn
        happen(now, "piece_laid", piece=piece, cell=list(cell), turn=turn)
        for car, far in enumerate(lay.ways_of(plan, laid), 1):
            if far is not None and car not in linked:
                linked.add(car)
                happen(now, "car_linked", car=car)
    far = lay.ways_of(plan, layout)
    go = now + 3.0
    happen(go, "dispatched")
    for k in order_of(far):
        happen(go + 2 + 0.8 * far[k], "coupled", car=k + 1)
    happen(go + 3 + 0.8 * max(far), "train_at_rest")
    t = np.append(np.arange(0.01, game.seconds, 0.05), game.seconds)  # a recording ends with the row in which the round is over
    return plan, layout, {"t": t, "running": t >= go, "events": game.events, "about": {"plan": "win" if in_order else "lose", "seed": seed, "rules_off": [], "layout_version": lay.VERSION}}


@unittest.skipUnless(find_spec("numpy"), "needs numpy")
class Explained(unittest.TestCase):
    def test_what_the_film_says_about_the_order_is_what_happens(self):
        import film

        for seed in SEEDS:
            for in_order in (True, False):
                plan, _, record = played(seed, in_order)
                stops = film.stops_of(record, plan)
                self.assertEqual(len(stops), 2 if in_order else 3, seed)
                order = [k + 1 for k in order_of(film.lengths_at(record, plan, stops[1][0]))]
                self.assertIn("arrive as {}, {}, {}.".format(*order), " ".join(stops[1][1]))
                self.assertEqual("right order" in " ".join(stops[1][1]), in_order)
                arrived = film.arrival(record)
                self.assertEqual(arrived, order[:len(arrived)])
                if not in_order:
                    last = record["events"][-1]
                    self.assertEqual(last["event"], "wrong_coupling_order")
                    self.assertIn(f"{last['car']}", stops[2][1][0])
                    self.assertIn(f"Car {last['wanted']} belongs there.", stops[2][1][1])

    def test_the_line_of_a_car_is_as_long_as_its_way(self):
        import film

        for seed in SEEDS:
            plan, layout, _ = played(seed, True)
            for start, far in zip(plan["starts"], lay.ways_of(plan, layout)):
                line = film.line_of(layout, start, plan["exit_row"])
                steps = [math.dist(a, b) for a, b in zip(line, line[1:])]
                self.assertAlmostEqual(sum(steps) / lay.PITCH, far, delta=0.03)
                self.assertLess(max(steps), lay.PITCH + 1e-9)

    @unittest.skipUnless(find_spec("PIL"), "needs Pillow")
    def test_the_lines_fit_into_their_box(self):
        from PIL import ImageFont

        import film

        font = ImageFont.load_default(32)
        for seed in SEEDS:
            for in_order in (True, False):
                plan, _, record = played(seed, in_order)
                for stop in film.stops_of(record, plan):
                    self.assertLessEqual(len(stop[1]), 5)
                    for line in stop[1]:
                        self.assertLess(font.getlength(line), film.SMALL[0] - 24, line)

    def test_the_film_stops_before_a_hand_touches_a_car(self):
        import film

        plan, _, record = played(1, False)
        events = [e for e in record["events"] if e["event"] in ("piece_laid", "car_linked")]
        placed = events[-1]["t"]
        record["events"] = [*events, {**events[-1], "t": placed + 3.0, "event": "car_touched", "car": 2}]
        record["about"]["plan"] = "swap_cars"
        start, before, last = film.stops_of(record, plan)
        self.assertTrue(placed < before[0] < placed + 3.0 == last[0])
        self.assertIn("for car 2,", before[1][1])
        self.assertEqual((before[2:], last[3]), ((False, False), True))

    @unittest.skipUnless(find_spec("PIL"), "needs Pillow")
    def test_no_words_of_the_display_lie_over_each_other(self):
        """With 14 pieces left, as at the start of level 1-13A."""
        from PIL import Image, ImageDraw

        import film

        record, drawn = {"about": {"plan": "win", "seed": 113, "rules_off": []}, "events": [], "t": [0.0]}, []
        real = ImageDraw.ImageDraw.text

        def text(self, at, words, **how):
            drawn.append((words, self.textbbox(at, words, **{k: v for k, v in how.items() if k in ("font", "anchor")})))
            real(self, at, words, **how)

        with mock.patch.object(ImageDraw.ImageDraw, "text", text):
            film.caption(Image.new("RGB", (film.WIDE, film.HIGH)), record, lay.layout_of(113), 0.0, 0, 1.0)
        sign = film.boxes([])[1]
        inside = [(words, box) for words, box in drawn if sign[1] <= box[1] and box[3] <= sign[3] and box[0] >= sign[0]]
        self.assertIn("14", [words for words, _ in inside])
        self.assertEqual(len(inside), 9)
        for k, (words, a) in enumerate(inside):
            self.assertLess(a[2], sign[2] - 4, words)
            for other, b in inside[:k]:
                self.assertFalse(a[0] < b[2] + 6 and b[0] < a[2] + 6 and a[1] < b[3] and b[1] < a[3], (words, other))

    @unittest.skipUnless(find_spec("PIL"), "needs Pillow")
    def test_score_and_picture_come_from_the_same_row(self):
        import numpy as np
        from PIL import ImageDraw

        import film

        plan, _, record = played(1, True)
        rows, empty, cameras = [], np.zeros((film.HIGH, film.WIDE, 3), np.uint8), set()
        real = film.caption

        def caption(image, film_, plan_, now, row, speed, stop=None, above=False):
            lines = []
            with mock.patch.object(ImageDraw.ImageDraw, "text", lambda self, at, words, **_: lines.append(words)):
                real(image, film_, plan_, now, row, speed, stop, above)
            rows.append((now, row, lines, stop))
            return image

        def draw_level(row, camera):
            cameras.add((camera, bool(record["running"][row])))
            return empty

        with mock.patch.object(film, "caption", caption), mock.patch.object(film, "RATE", 1), mock.patch.object(film, "STOP_S", 1.0):
            for _ in film.frames(record, plan, draw_level, lambda now: [(1, [(0.1, 0.1), (0.2, 0.2)])], 1.0, None):
                pass  # a list of all pictures would take gigabytes
        self.assertEqual(len([row for row in rows if row[3]]), 2)
        self.assertIn(("robot/wrist", False), cameras)
        self.assertNotIn(("robot/wrist", True), cameras)
        for now, row, lines, _ in rows:
            shown = float(record["t"][row])
            self.assertLessEqual(shown, max(now, float(record["t"][0])) + 2e-3)
            past = [e for e in record["events"] if e["t"] <= shown + 1e-3]
            goals, score = (past[-1]["sub_goals"], past[-1]["score"]) if past else (0, 0)
            self.assertIn(f"score {score}    sub-goals {goals}/8", lines[0])
            linked = {e["car"] for e in past if e["event"] == "car_linked"}
            ways = [next(line for line in lines if line.startswith(f"car {k}  ")) for k in (1, 2, 3)]
            self.assertEqual({k for k, line in enumerate(ways, 1) if "not linked" not in line}, linked)
            self.assertIn(str(plan["most"] - len(film.track_at(record, shown))), lines)  # the pieces that are left, as the game shows them
        self.assertIn("sub-goals 8/8", rows[-1][2][0])


if __name__ == "__main__":
    unittest.main()

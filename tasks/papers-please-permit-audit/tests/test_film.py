"""The film without a renderer: where it stops, and what it writes."""

import unittest

import_error = None
try:
    import numpy as np
    from PIL import Image  # noqa: F401

    import film
except ImportError as fault:
    import_error = str(fault)

from env import layout as lay


def made_up(plan, lifts):
    """A short recording. Each traveller takes 10 s. Those in `lifts` have their permit read from second 3 to 4."""
    t = np.arange(0, 10 * len(plan["travellers"]), 0.05, dtype=np.float32)
    turn = (t // 10).astype(np.uint8)
    doing = np.array([int(3 <= s % 10 < 4 and int(s // 10) in lifts) for s in t], np.uint8)
    events = []
    for k in range(len(plan["travellers"])):
        events += [{"t": 10 * k + 0.5, "event": "papers_arrive", "traveller": k + 1}, *([{"t": 10 * k + 2.0, "event": "permit_uncovered", "traveller": k + 1}] if k in lifts else []),
                   {"t": 10 * k + 7.0, "event": "stamped", "traveller": k + 1, "color": "red"}]
        events.append({"t": 10 * k + 9.9, "event": "judged_right", "traveller": k + 1})
    return {"t": t, "turn": turn, "doing": doing, "actions": np.array(["other", "reading"]), "events": events, "score": turn, "right": turn, "about": {"plan": "made_up", "seed": 4, "rules_off": []}, "marks": [[]] * len(t)}


@unittest.skipIf(import_error, import_error)
class Film(unittest.TestCase):
    def setUp(self):
        self.plan = lay.layout_of(4)

    def test_it_stops_once_for_a_wrong_permit_and_once_for_a_good_one(self):
        flaws = [t["flaw"] or "" for t in self.plan["travellers"]]
        lifts = {k for k, flaw in enumerate(flaws) if not flaw.startswith("passport")}
        stops = film.stops_of(made_up(self.plan, lifts), self.plan)
        self.assertEqual(len(stops), 2)
        self.assertTrue(all(abs(when % 10 - 3.95) < 0.06 for when, _, _ in stops))

    def test_it_stops_at_every_citation_and_says_why(self):
        recording = made_up(self.plan, set())
        wrong = next(k for k, t in enumerate(self.plan["travellers"]) if (t["flaw"] or "").startswith("permit"))
        recording["events"].append({"t": 10 * wrong + 9.95, "event": "citation", "traveller": wrong + 1})
        (when, _, lines), = film.stops_of(recording, self.plan)
        self.assertIn("never lifted", lines[-1])
        self.assertIn(f"traveller {wrong + 1}", lines[0])

    def test_frames_have_the_right_size_and_every_camera_the_same(self):
        asked = []

        def draw(row, camera):
            asked.append(camera)
            return np.zeros((film.BIG[1], film.BIG[0], 3), np.uint8)

        made = list(film.frames(made_up(self.plan, set()), self.plan, draw, 1.0, 0.2, begin=8.0))
        self.assertEqual(len(made), 6)
        self.assertEqual({picture.shape for picture in made}, {(1080, 1920, 3)})
        self.assertEqual(asked[:3], ["player", "desk", "robot/wrist"])

    def test_the_permit_stays_hidden_until_it_lies_open(self):
        """The band differs between a round that lifts and one that does not, and only after the permit lies open."""
        draw = lambda row, camera: np.zeros((film.BIG[1], film.BIG[0], 3), np.uint8)
        at = lambda lifts, second: next(film.frames(made_up(self.plan, lifts), self.plan, draw, 1.0, None, begin=second))[film.BAND:, 1290:]
        self.assertTrue((at({0}, 1.5) == at(set(), 1.5)).all())
        self.assertFalse((at({0}, 2.5) == at(set(), 2.5)).all())


if __name__ == "__main__":
    unittest.main()

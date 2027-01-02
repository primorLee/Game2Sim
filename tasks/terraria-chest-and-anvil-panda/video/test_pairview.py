"""Run with python -S -m unittest video.test_pairview from a task directory."""

import unittest

if __package__:
    from .pairview.timing import (
        Cut,
        SyncError,
        check,
        check_windows,
        fit,
        full,
        stamp,
        timeline,
        validate,
    )
else:
    from pairview.timing import (
        Cut,
        SyncError,
        check,
        check_windows,
        fit,
        full,
        stamp,
        timeline,
        validate,
    )


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.m = dict(
            version=1,
            trial="A",
            goal="Open the gate",
            plan="win",
            seed=7,
            player="hall",
            robot="front",
            hz=100,
            fps=20,
            end=1502,
            fast=4,
            canvas=[1280, 720],
            events=[dict(tick=860, name="contact")],
        )
        self.p, self.r = self.tracks(full(self.m))

    def tracks(self, seq):
        return [
            [stamp(self.m, "player", c, (1920, 1080), (0, 0, 1280, 720)) for c in seq],
            [stamp(self.m, "robot", c, (640, 480), (945, 360, 320, 240)) for c in seq],
        ]

    def test_mixed_aspects(self):
        self.assertEqual(fit((640, 480), (920, 400, 340, 180)), (970, 400, 240, 180))
        self.assertEqual(check(self.m, self.p, self.r)[-1], Cut(301, 1502, 0))

    def test_dropped(self):
        self.r.pop(34)
        with self.assertRaisesRegex(SyncError, "expected"):
            check(self.m, self.p, self.r)

    def test_one_frame_late(self):
        self.r[50]["tick"] += 5
        with self.assertRaisesRegex(SyncError, "timestamp"):
            check(self.m, self.p, self.r)

    def test_same_stamp_wrong_image_order(self):
        self.p[6]["frame"] = 7
        with self.assertRaisesRegex(SyncError, "reordered"):
            check(self.m, self.p, self.r)

    def test_swap(self):
        with self.assertRaisesRegex(SyncError, "camera ID"):
            check(self.m, self.r, self.p)

    def test_duplicate_view(self):
        self.m["robot"] = self.m["player"]
        with self.assertRaisesRegex(SyncError, "different IDs"):
            check(self.m, self.p, self.r)

    def test_cross_trial(self):
        self.p[0]["trial"] = "B"
        with self.assertRaisesRegex(SyncError, "trial ID"):
            check(self.m, self.p, self.r)

    def test_stretch(self):
        self.r[0]["rect"][2] -= 8
        with self.assertRaisesRegex(SyncError, "aspect"):
            check(self.m, self.p, self.r)

    def test_crop(self):
        self.r[0]["rect"][0] += 60
        with self.assertRaisesRegex(SyncError, "bounds"):
            check(self.m, self.p, self.r)

    def test_different_scores(self):
        self.p[38]["score"] = 2
        self.r[38]["score"] = 1
        with self.assertRaisesRegex(SyncError, "score"):
            check(self.m, self.p, self.r)

    def test_canvas(self):
        for field in (None, [], [10.0, 12], [1280, 719], [1280, -4], [True, 2]):
            with self.assertRaisesRegex(SyncError, "Canvas"):
                validate(dict(self.m, canvas=field))

    def test_protection(self):
        route = timeline(self.m)
        self.assertTrue(any(c.speed == 4 for c in route))
        self.assertEqual(
            [c.tick for c in route if 660 <= c.tick <= 860], list(range(660, 861, 5))
        )
        self.assertEqual(check(self.m, *self.tracks(route), selected=True), route)
        bad = route.copy()
        i = next(i for i, c in enumerate(route) if c.tick == 700)
        bad[i] = Cut(140, 700, 2)
        del bad[i + 1]
        with self.assertRaisesRegex(SyncError, "Fast playback"):
            check_windows(self.m, bad)

    def test_short_trial(self):
        self.m.update(end=2, events=[dict(name="end", tick=2)])
        self.assertEqual(timeline(self.m), [Cut(0, 0, 1), Cut(1, 2, 0)])
        check_windows(self.m, timeline(self.m))


if __name__ == "__main__":
    unittest.main()

"""The words on a video have to belong to the same moment as its picture. Draws nothing, and skips itself without numpy and Pillow."""

import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent


@unittest.skipUnless(find_spec("numpy") and find_spec("PIL"), "needs numpy and Pillow")
class Film(unittest.TestCase):
    def told(self, name):
        """For every picture of the video: its moment, the row it shows, and the line on top."""
        import numpy as np
        from PIL import ImageDraw

        import film as maker
        from env.recording import load

        film, out, empty = load(HERE / "results" / "rounds" / name), [], np.zeros((64, 64, 3), np.uint8)

        def caption(picture, film, now, row, robot, camera, speed, lesson=None):
            lines = []
            with mock.patch.object(ImageDraw.ImageDraw, "text", lambda self, at, words, **_: lines.append(words)):
                real(picture, film, now, row, robot, camera, speed, lesson)
            out.append((now, row, lines[0], lesson))
            return picture

        real = maker.caption
        with mock.patch.object(maker, "caption", caption), mock.patch.multiple(maker, WIDE=64, HIGH=64, INSET=(4, 4), LEFT=0, GATE_TOP=0, ROBOT_TOP=0):
            pictures = sum(1 for _ in maker.frames(film, lambda row, camera, size: empty[:size[1], :size[0]].copy(), 1.0, None))
        self.assertGreaterEqual(pictures, len(out))
        return film, out

    def test_gems_and_sub_goals_change_in_the_same_picture(self):
        for name, last, stops in (("win-300.npz", "gems 4/4   sub-goals 8/8", 0), ("lose-300.npz", "gems 3/4   sub-goals 5/8", 2)):
            film, out = self.told(name)
            self.assertIn(last, out[-1][2])
            self.assertEqual(sum(bool(lesson) for *_, lesson in out), stops)
            for now, row, words, _ in out:
                shown = float(film["t"][row])
                self.assertLessEqual(shown, max(now, float(film["t"][0])) + 2e-3)
                past = [e for e in film["events"] if e["t"] <= shown + 1e-3]
                gems, goals = (past[-1]["score"], past[-1]["sub_goals"]) if past else (0, 0)
                self.assertIn(f"gems {gems}/4   sub-goals {goals}/8", words, (name, now))


if __name__ == "__main__":
    unittest.main()

"""Cross-check the movie against the archived states and scalar detector."""

import unittest
from importlib.util import find_spec
from pathlib import Path

from env.layout import door_box, layout_for, walls
from env.recording import read
from env.security import observers, pan, patrol, viewpoints, visible

TASK = Path(__file__).resolve().parents[1]
HAS_RENDER = all(find_spec(module) for module in ("numpy", "PIL"))


class Sight(unittest.TestCase):
    def test_cover_and_rush_at_the_same_instant(self):
        win, lose = (read(TASK / "results/games" / f"{kind}-0.json.gz") for kind in ("win", "lose"))
        before = lose["frames"][-2]
        waiting = next(f for f in win["frames"] if f["t"] == before["t"])
        self.assertEqual(waiting["security"], before["security"])
        layout = win["report"]["start"]["layout"]
        blocks = {k: b for k, b in walls(layout) if b[2] < 1.6}
        watch = before["security"]
        door = door_box(layout, layout["mirror"] * watch[3])

        def sight(f):
            return observers(layout, f["q"][:2], watch[:3], watch[4], (*blocks.values(), door), watch[-1])

        self.assertEqual(sight(waiting), (False, False))
        self.assertEqual(sight(before), (True, False))
        del blocks["pillar_1"]
        self.assertTrue(sight(waiting)[0])


@unittest.skipUnless(HAS_RENDER, "requires the renderer's array and imaging libraries")
class Dashboard(unittest.TestCase):
    def test_grid_matches_scalar_sightlines(self):
        import numpy as np

        from env.minimap import field

        xs = np.linspace(0.03, 15.78, 27)
        ys = np.linspace(-3.79, 3.78, 15)
        for seed in range(160):
            layout = layout_for(seed)
            t = seed * 0.71
            guard, yaw = patrol(layout, t), pan(layout, t)
            eyes = viewpoints(layout, guard, yaw)
            solids = tuple(b for _, b in walls(layout) if b[2] < 1.6) + (door_box(layout, seed % 3 * 0.94),)
            for key, eye, angle in zip(("guard", "cctv"), eyes, (guard[2], yaw)):
                # Also exercise rays parallel to the faces of a solid.
                x, y = np.append(xs, eye[0]), np.append(ys, eye[1])
                mask = field(key, eye, angle, x, y, solids)
                expected = [[visible(key, eye, angle, (a, b), solids) for a in x] for b in y]
                np.testing.assert_array_equal(mask, expected, err_msg=f"{seed} {key}")

    def test_track_preserves_every_sample_and_both_alarms(self):
        from env.render import Track, camera_times
        from env.shots import Edit

        for kind in ("win", "lose"):
            data = read(TASK / "results/games" / f"{kind}-0.json.gz")
            track = Track(data)
            for f in track.frames:
                frame = track.sample(f["t"])
                self.assertEqual(list(frame["vision"]), f["vision"])
                self.assertEqual(frame["hud"], f["hud"])
            if kind == "win":
                for t, obj, index in zip(camera_times(track), ("vault_lever", "bag_1"), (-1, 0)):
                    contact = track.frames[track.times.index(t)]
                    self.assertIn(obj, contact["bilateral_contact"])
                    self.assertGreater(min(contact["fingers"][index]), 1.0)
            times = list(Edit(track).times(24))
            self.assertLessEqual(len(times) + 48, 24 * 180)
            alarms = [track.sample(t)["vision"] for t, speed in times if speed == 1]
            self.assertTrue(any(pair[0] for pair in alarms))
            if kind == "win":
                self.assertTrue(any(pair[1] for pair in alarms))

    def test_cutaway_both_feeds_come_from_the_intact_bank(self):
        from types import SimpleNamespace
        from unittest.mock import patch

        from env.film import frames
        from env.render import Track
        from env.shots import Edit

        class Projector:
            visible = True

            def show(self, f, view, settle):
                return {k: (k, self.visible, f["t"]) for k in ("overview", "robot_head", "robot_wrist")}

            def show_part(self, path, visible):
                self.visible = visible

        projector = Projector()
        projector.draw = SimpleNamespace(show=projector.show_part)
        track = Track(read(TASK / "results/games/lose-0.json.gz"))
        samples = [(t, 1) for t in (0.0, 0.5, 4.0, 8.9)]
        with patch("env.film.composite", side_effect=lambda views, *args: views):
            results = list(frames(Edit(track), projector, samples, settle=1))
        self.assertTrue(projector.visible)
        self.assertEqual(len(results), len(samples))
        for (t, _, views), section in zip(results, (True, True, False, True)):
            for key in ("robot_head", "robot_wrist"):
                self.assertEqual(views[key], (key, True, t))
            self.assertEqual(views["overview"], ("overview", not section, t))

    def test_model_bounds_include_every_vertex_and_no_fallback(self):
        import numpy as np

        from env.dressing import meshes, stock
        from env.shapes import Skin, bounds, placed
        from env.stuff import ROOT, photographs

        if not (ROOT / "models").is_dir():
            self.skipTest("download the visual models to check mesh extents")
        for seed in (0, 1):
            for prop in stock(layout_for(seed)):
                model = meshes(prop)
                for mesh, colour in model:
                    self.assertIsInstance(mesh, Skin, prop.name)
                    self.assertIsNotNone(photographs(colour.stuff))
                low, high = bounds(placed(model, prop.at))
                np.testing.assert_allclose(np.r_[low, high], prop.box, atol=1e-6)

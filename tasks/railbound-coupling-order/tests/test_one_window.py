"""Counts renderers, canvases, and windows while look/stills.py draws, without a graphics card and without the files of other people.

A false renderer takes the place of the one of MuJoCo. It follows the rule of MuJoCo 4.2.0 (FilamentContext::ValidateSwapChains): if the largest
width or height of a viewport differs from that of the last call, there is a new swap chain, which is a new window on a Mac that never goes away.
"""

import collections.abc
import contextlib
import io
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

try:
    import mujoco
    import numpy as np
    import PIL  # noqa: F401

    if not hasattr(collections.abc, "Buffer"):  # Python 3.11. The real renderer needs 3.12
        collections.abc.Buffer = bytes
    from mujoco import mjrf
    from mujoco.rendering.filament.renderer import View as Shot

    from look import stills
    from look import view as look_view

    MISSING = None
except ImportError as fault:  # as in the check on GitHub
    MISSING = f"needs MuJoCo with its renderer: {fault}"

WIDE, HIGH = 1920, 1080
SMALL = '<mujoco><worldbody><body name="robot/hand"><joint/><geom size="0.1"/><camera name="robot/wrist"/></body><camera name="above"/></worldbody></mujoco>'


class Counts:
    def __init__(self):
        self.contexts = self.renderers = self.canvases = self.windows = self.pictures = 0
        self.extent, self.targets = None, {}


@contextlib.contextmanager
def counted():
    """The parts of MuJoCo that look/view.py uses, as far as they make windows."""
    told = Counts()

    class Context:
        def __init__(self, *_):
            told.contexts += 1
            told.extent = None

    class Renderer:
        def __init__(self, *_):
            told.renderers += 1

        def target(self, name, array):
            told.canvases += 1
            told.targets[name] = array

        def scene(self, _):
            return None

        def render(self, shots):
            told.pictures += 1
            right = top = 0
            for shot in shots:
                high, wide = told.targets[shot.target].shape[:2]
                left, bottom, w, h = shot.viewport or (0, 0, 1, 1)
                right, top = max(right, round(wide * (left + w))), max(top, round(high * (bottom + h)))
                told.targets[shot.target][:] = 100
            if (right, top) != told.extent:
                told.windows, told.extent = told.windows + 1, (right, top)

    renderer, scene = types.SimpleNamespace(Renderer=Renderer, View=Shot), types.SimpleNamespace(ModelScene=lambda *_: types.SimpleNamespace(update=lambda _: None))
    with contextlib.ExitStack() as all_of:
        for one in (
            mock.patch.object(mjrf, "Context", Context), mock.patch.object(look_view.View, "renderers", 0), mock.patch.object(sys, "version_info", (3, 12)),
            mock.patch.dict(sys.modules, {"mujoco.rendering.filament.renderer": renderer, "mujoco.rendering.filament.model_scene": scene}),
            mock.patch.object(look_view, "dress", lambda *_: mujoco.MjSpec.from_string(SMALL)), mock.patch.object(look_view, "windows", lambda *_: told.windows),
            mock.patch.object(stills, "windows", lambda *_: told.windows), contextlib.redirect_stdout(io.StringIO()),
        ):
            all_of.enter_context(one)
        yield told


@unittest.skipIf(MISSING, MISSING)
class OneWindow(unittest.TestCase):
    def draw(self, *more):
        """Runs the whole of look/stills.py on a false round."""
        rows = {"scene": 0, "work": 0, "close": 0, "above": 0, "hand": 0, "train": 0}
        film = {"about": {"seed": 300}, "qpos": np.zeros((1, 1)), "t": np.zeros(1)}
        with tempfile.TemporaryDirectory() as out, counted() as told, mock.patch.object(stills, "load", lambda _: film), mock.patch.object(stills, "moments", lambda _: (rows, [2, 1])):
            with mock.patch.object(sys, "argv", ["stills.py", "round.npz", "--out", out, *more]):
                stills.main()
            from PIL import Image

            self.made = {}
            for path in Path(out).iterdir():
                with Image.open(path) as picture:
                    self.made[path.name] = picture.size
        return told

    def test_all_pictures_share_one_renderer_one_canvas_and_one_window(self):
        told = self.draw()
        self.assertEqual((told.contexts, told.renderers, told.canvases, told.windows, told.pictures), (1, 1, 1, 1, 5))
        self.assertEqual(self.made, {"1_scene.jpg": (WIDE, HIGH), "2_close.jpg": (WIDE, HIGH), "3_work.jpg": (WIDE, HIGH), "4_eyes.jpg": (WIDE, HIGH // 2)})

    def test_small_pictures_are_drawn_large(self):
        told = self.draw("--only", "scene", "close", "--shrink", "3")
        self.assertEqual((told.windows, told.extent, told.pictures), (1, (WIDE, HIGH), 2))
        self.assertEqual(self.made, {"close.jpg": (640, 360), "scene.jpg": (640, 360)})

    def test_the_count_catches_a_small_picture_in_a_corner(self):
        with counted() as told, look_view.View(None, WIDE, HIGH) as view:
            view.start()
            for wide in (WIDE, 640):
                view.drawer.render([Shot(scene="room", target="picture", viewport=(0.0, 0.0, wide / WIDE, wide / WIDE), camera=mujoco.MjvGLCamera())])
            self.assertEqual((told.renderers, told.canvases, told.windows), (1, 1, 2))

    def test_a_process_cannot_make_a_second_renderer(self):
        with counted() as told:
            for turn in range(2):
                with look_view.View(None, WIDE, HIGH) as view:
                    with self.assertRaises(RuntimeError) if turn else contextlib.nullcontext():
                        view.picture(np.zeros(1), "above")
            self.assertEqual(told.renderers, 1)


if __name__ == "__main__":
    unittest.main()

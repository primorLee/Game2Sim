"""Counts renderers, canvases, and windows while look/stills.py draws, without a graphics card and without the assets.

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

if not hasattr(collections.abc, "Buffer"):  # Python 3.11. The real renderer needs 3.12
    collections.abc.Buffer = bytes
try:
    import mujoco
    import numpy as np
    from mujoco import mjrf
    from mujoco.rendering.filament.renderer import View as Shot

    from look import stills, view as look_view, windows
except ImportError as fault:  # as in the first check on GitHub
    raise unittest.SkipTest(str(fault))

WIDE, HIGH = 1920, 1080
SMALL = """<mujoco><worldbody><light name="sun"/><light name="sky light"/><light name="lamp"/>
<body name="robot/hand"><joint/><geom size="0.1"/><camera name="robot/wrist"/></body><camera name="desk"/></worldbody></mujoco>"""


class Counts:
    def __init__(self):
        self.contexts = self.renderers = self.canvases = self.windows = self.pictures = 0
        self.extent, self.targets = None, {}


class Light:
    def set_intensity(self, _):
        pass


def false_graphics(told):
    """The parts of MuJoCo that look/view.py uses, as far as they make windows."""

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

    scene = types.SimpleNamespace(update=lambda _: None, get_light=lambda _: Light())
    return Context, types.SimpleNamespace(Renderer=Renderer, View=Shot), types.SimpleNamespace(ModelScene=lambda *_: scene)


@contextlib.contextmanager
def counted():
    told = Counts()
    context, renderer, scene = false_graphics(told)
    with contextlib.ExitStack() as all_of:
        for one in (
            mock.patch.object(mjrf, "Context", context), mock.patch.object(look_view.View, "renderers", 0, create=True),
            mock.patch.dict(sys.modules, {"mujoco.rendering.filament.renderer": renderer, "mujoco.rendering.filament.model_scene": scene}),
            mock.patch.object(look_view, "dress", lambda *_: mujoco.MjSpec.from_string(SMALL)), mock.patch.object(look_view, "show", lambda *_: None),
            mock.patch.object(windows, "count", lambda *_: told.windows), contextlib.redirect_stdout(io.StringIO()),
        ):
            all_of.enter_context(one)
        yield told


def old_picture(view, wide, high):
    """How look/view.py drew before: a small picture in a corner of the large canvas."""
    eye = mujoco.mjv_camera2GLCamera(view.model, view.data, look_view.from_to((1, 1, 1), (0, 0, 0)))
    view.drawer.render([Shot(scene="booth", target="canvas", viewport=(0.0, 0.0, wide / view.wide, high / view.high), camera=eye)])


class OneWindow(unittest.TestCase):
    def draw(self, *more):
        """Runs the whole of look/stills.py on a false round."""
        when = {"turn": 0, "arrived": 0, "lifted": 0, "side by side": 0, "read": 0, "stamped": 0}
        film = {"about": {"seed": 4, "pace": 1.0}, "events": [], "score": [25], "qpos": np.zeros((1, 1)), "marks": [[]], "t": np.zeros(1)}
        with tempfile.TemporaryDirectory() as out, counted() as told, mock.patch.object(stills, "load", lambda _: film), mock.patch.object(stills, "moments", lambda *_: when), mock.patch.object(stills, "both_seen", lambda *_: 0):
            with mock.patch.object(sys, "argv", ["stills.py", "round.npz", "--out", out, *more]):
                stills.main()
            self.made = sorted(path.name for path in Path(out).iterdir())
        return told

    def test_search_and_all_pictures_share_one_renderer_one_canvas_and_one_window(self):
        told = self.draw("--search", "--more")
        self.assertEqual((told.contexts, told.renderers, told.canvases, told.windows), (1, 1, 1, 1))
        self.assertEqual(told.pictures, 2 + 27 + 8)  # the trial, the mixtures of light, and the pictures
        self.assertEqual(self.made, ["1_scene.jpg", "2_close.jpg", "3_work.jpg", "4_eyes.jpg", "light.jpg", "more_ceiling.jpg", "more_front.jpg", "more_stamp.jpg"])

    def test_the_count_catches_the_old_way(self):
        with counted() as told, look_view.View(None, WIDE, HIGH) as view:
            view.start()
            old_picture(view, 640, 360)
            self.assertEqual(told.windows, 1)
            old_picture(view, WIDE, HIGH)
            self.assertEqual((told.renderers, told.canvases, told.windows), (1, 1, 2))  # one canvas, and still a second window

    def test_a_view_stops_as_soon_as_a_picture_brings_a_window(self):
        with counted() as told, look_view.View(None, WIDE, HIGH) as view:
            view.start()
            old_picture(view, 640, 360)
            view.first_count = told.windows
            with self.assertRaisesRegex(SystemExit, "STOPPED"):
                view.picture(np.zeros(1), "desk")

    def test_a_process_cannot_make_a_second_renderer(self):
        with counted() as told:
            for turn in range(2):
                with look_view.View(None, WIDE, HIGH) as view:
                    with self.assertRaises(RuntimeError) if turn else contextlib.nullcontext():
                        view.picture(np.zeros(1), "desk")
            self.assertEqual(told.renderers, 1)

    def test_shrunk_takes_the_mean(self):
        picture = np.zeros((6, 9, 3), np.uint8)
        picture[:3, :3] = 90
        small = look_view.shrunk(picture, 3)
        self.assertEqual(small.shape, (2, 3, 3))
        self.assertEqual((small[0, 0, 0], small[0, 1, 0]), (90, 0))


if __name__ == "__main__":
    unittest.main()

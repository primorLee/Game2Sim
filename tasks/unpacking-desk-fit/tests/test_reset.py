import importlib.util
import unittest

from env.layout import layout


class Reset(unittest.TestCase):
    def test_seed_repeatability(self):
        self.assertEqual(layout(4201), layout(4201))
        self.assertNotEqual(layout(4201), layout(4202))


@unittest.skipUnless(importlib.util.find_spec("pybullet"), "Install PyBullet for CPU replay")
class Physics(unittest.TestCase):
    def test_interface(self):
        from env.trial import Session

        with Session(4201) as session:
            picture = session.act("travel", 0.1, 0.2)
            self.assertEqual(picture["desk"].shape, (216, 384, 4))
            self.assertEqual(picture["wrist"].shape, (216, 384, 4))
            self.assertEqual(session.act("submit")["outcome"], "incomplete")

    def test_control_changes_only_validation(self):
        from env.trial import run

        a = run("first_free", 4201)
        b = run("first_free", 4201, ("fit",))
        self.assertEqual(a["start"], b["start"])
        self.assertFalse(a["completed"])
        self.assertFalse(a["timed_out"])
        self.assertTrue(b["completed"])
        tools_a = [e for e in a["events"] if "args" in e]
        tools_b = [e for e in b["events"] if "args" in e]
        self.assertEqual(tools_b, tools_a[: len(tools_b)])

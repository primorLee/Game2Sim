import json
import unittest
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace


@unittest.skipUnless(all(find_spec(m) for m in ("mujoco", "numpy", "PIL")), "requires simulator")
class Contact(unittest.TestCase):
    def rig(self, profile="nominal", seed=35):
        from env.runtime import Run

        name = json.loads((Path(__file__).resolve().parents[1] / "task.json").read_text())[
            "arm_model"
        ]
        s = Run(name, seed, "rig", ("slider_drift",), record=False, profile=profile)
        s.hand.aligned = True
        s.open()
        return s

    def test_all_nine_digits_without_a_camera(self):
        from env.operator import TOUR

        s = self.rig()
        for num in range(1, 10):
            # A fixture can present any symbol. The controller never receives it.
            slide = SimpleNamespace(direction=0, layout={"clues": [(num, "red")]})
            s.circuit.show(slide)
            s.hold(0.18)
            self.assertEqual(s.cue(), num)
            self.assertEqual(tuple(e["dot"] for e in s.game.events[-7:-1]), TOUR)
        self.assertIsNone(s.renderer)
        self.assertEqual(s.game.direction, 0)
        self.assertEqual(s.game.strikes, 0)
        self.assertTrue(all(e["event"] != "pad_press" for e in s.game.events))

    def test_no_touch_sensor_no_digit(self):
        s = self.rig()
        s.hand.touch_enabled = False
        self.assertIsNone(s.cue())
        self.assertEqual(s.hand.bits, [0] * 6)

    def test_signal_requires_sustained_contact(self):
        from env.operator import digit, tactile_vote

        self.assertEqual(tactile_vote([0.0, 0.0, 1.5, 0.0, 0.0]), 0)
        self.assertEqual(tactile_vote([0.88, 0.92, 1.0, 0.91, 0.86]), 1)
        self.assertIsNone(tactile_vote([0.2] * 5))
        self.assertIsNone(digit([1, 0, None, 1, 0, 0]))
        self.assertIsNone(digit([0, 0, 0, 0, 0, 0]))
        self.assertEqual(digit([0, 1, 0, 1, 0, 0]), 9)

    def test_real_short_stroke_and_recovery(self):
        for control in (False, True):
            s = self.rig("keys", 2)
            s.hand.adapt = control
            s.press("down")
            self.assertEqual(s.game.direction, int(control))
            self.assertEqual(s.game.strikes, 0)
            self.assertEqual(sum(e["event"] == "short_stroke" for e in s.game.events), 1)
            self.assertEqual(
                sum(e["event"] == "press_recovered" for e in s.game.events), int(control)
            )
            self.assertLess(abs(s.d.joint("key_down").qpos[0]), 0.00035)

    def test_fitted_geometry_independent_of_reference(self):
        from env.fixture import fit
        from env.rules import setup

        self.assertEqual(fit(56), fit(56))
        self.assertNotEqual(fit(56), fit(55))
        self.assertEqual(setup(56)["clues"], setup(56, manual_seed=5)["clues"])
        self.assertNotEqual(setup(56)["manual_dir"], setup(56, manual_seed=5)["manual_dir"])

    def test_register_changes_only_controller_coordinates(self):
        import numpy as np

        s = self.rig()
        q = s.d.qpos.copy()
        x = s.d.xpos.copy()
        s.rebase(np.array([-0.008, 0.003]))
        np.testing.assert_array_equal(q, s.d.qpos)
        np.testing.assert_array_equal(x, s.d.xpos)

    def test_joint_port_never_offers_device_actuation(self):
        import numpy as np
        from env.control import JointSession

        session = JointSession(101)
        self.assertTrue(all(k.startswith(("A_", "B_", "C_")) for k in session.motors))
        self.assertNotIn("messages", session.observe("B", images=False))
        self.assertIn("probe_N", session.observe("A", images=False))
        self.assertEqual(len(session.motors), sum(len(session.specs(r)) for r in "ABC"))
        poses = {r: session.targets(r) for r in "ABC"}
        self.assertEqual(session.tick(poses)[-1], 0.01)
        with self.assertRaises(ValueError):
            session.tick({"A": np.full_like(poses["A"], np.nan)})
        with self.assertRaises(KeyError):
            session.tick({"dot_motor0": [0.006]})
        with self.assertRaises(PermissionError):
            session.send("C", "move", "right")
        session.close()

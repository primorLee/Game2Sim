import unittest
from importlib.util import find_spec
from pathlib import Path

HAS_MODEL = (
    Path(__file__).resolve().parents[1] / "downloads/franka_emika_panda/panda.xml"
).is_file() and (
    Path(__file__).resolve().parents[1] / "downloads/wonik_allegro/right_hand.xml"
).is_file()


@unittest.skipUnless(
    find_spec("mujoco") and HAS_MODEL, "needs MuJoCo and fetched Panda"
)
class Reset(unittest.TestCase):
    def test_recorded_metadata_matches_model(self):
        import numpy as np

        import audit
        from env.layout import layout
        from env.scene import build

        model = build(layout(1000))
        path = Path(__file__).resolve().parents[1] / "dataset/win-1000.npz"
        with np.load(path, allow_pickle=False) as archive:
            data = dict(archive)
        audit.metadata(data, model)
        for field in ("camera_pos", "geom_names", "bodies"):
            with self.subTest(field=field):
                bad = data[field].copy()
                if field == "camera_pos":
                    bad[0, 0] += 0.001
                else:
                    bad[0] = "incorrect"
                with self.assertRaises(AssertionError):
                    audit.metadata({**data, field: bad}, model)

    def test_stand_and_reset(self):
        import numpy as np

        from env.layout import layout
        from env.sim import Sim, Tools

        a = Sim(layout(12))
        b = Sim(layout(12))
        self.assertEqual(a.start, b.start)
        start = a.d.qpos.copy()
        Tools(a).wait(60)
        self.assertEqual(a.game.queued, 0)
        self.assertFalse(a.game.end)
        self.assertEqual(len(a.game.events), 1)
        self.assertLess(np.max(abs(a.d.qpos[24:] - start[24:])), 0.001)

    def test_shortcut_only_succeeds_with_release_disabled(self):
        from env.layout import layout
        from env.sim import Sim, Stop, Tools
        from policies.plans import shortcut

        for disabled in ((), ("release",)):
            sim = Sim(layout(17), disabled)
            tools = Tools(sim)
            try:
                shortcut(tools, sim.cfg["crops"])
            except Stop:
                self.assertTrue(disabled)
            events = [e["event"] for e in sim.game.events]
            self.assertIn("held_on_scale", events)
            if disabled:
                self.assertEqual(events.count("unreleased_credit"), 1)
                self.assertEqual(sim.game.end, "success")
            else:
                self.assertNotIn("unreleased_credit", events)
                self.assertEqual(tools.display(), (0, 1, 3))
                self.assertFalse(sim.game.end)
                tools.place()
                with self.assertRaises(Stop):
                    tools.press()
                self.assertEqual(sim.game.end, "success")

    def test_long_press_with_two_recipes(self):
        from env.layout import layout
        from env.sim import Sim, Stop, Tools

        sim = Sim(layout(1000), ("capacity",))
        tools = Tools(sim)
        labels = list(sim.cfg["crops"])
        for step, crop in enumerate("CWWWC"):
            i = labels.index(crop)
            labels[i] = "-"
            tools.take(i)
            tools.place()
            if step < 2:
                tools.press()
        self.assertEqual(tools.display(), (4, 2, 2))
        tools.press(hold=5)
        self.assertEqual(tools.display(), (2, 1, 3))
        with self.assertRaises(Stop):
            tools.press()
        self.assertEqual(sim.game.end, "success")
        self.assertEqual(sum(e["event"] == "button" for e in sim.game.events), 4)

    def test_tool_inputs_and_watchdog(self):
        from env.layout import layout
        from env.rules import LIMIT
        from env.sim import Sim, Stop, Tools

        sim = Sim(layout(19))
        tools = Tools(sim)
        for duration in [-1, float("nan"), float("inf")]:
            with self.assertRaises(ValueError):
                tools.press(duration)
            with self.assertRaises(ValueError):
                tools.wait(duration)
        self.assertEqual(sim.game.tick, 0)
        sim.game.tick = LIMIT - 1
        with self.assertRaises(Stop):
            tools.wait(10**30)
        self.assertEqual((sim.game.tick, sim.game.end), (LIMIT, "watchdog"))

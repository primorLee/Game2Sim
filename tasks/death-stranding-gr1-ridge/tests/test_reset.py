import os
import unittest
from importlib.util import find_spec

from env.fetch import MANIFEST, ROOT
from env.scene import describe

if not os.environ.get("DISPLAY"):
    os.environ.setdefault("MUJOCO_GL", "egl")


class Layout(unittest.TestCase):
    def test_risk_filter(self):
        from policies.plans import choose

        for seed in range(1000, 1160):
            data = describe(seed)["layout"]
            for leg, bad in data["hazards"].items():
                board = [
                    (int(j in bad), v * 100 / 1.55)
                    for j, v in enumerate(data["paths"][leg][1])
                ]
                self.assertNotIn(choose(board), bad)
                self.assertIn(choose(board, True), bad)

    def test_routes(self):
        layouts = set()
        for seed in range(1000, 1160):
            row = describe(seed)
            self.assertFalse(row["problems"])
            self.assertEqual(row, describe(seed))
            layouts.add(str(row["layout"]))
        self.assertEqual(len(layouts), 160)


@unittest.skipUnless(
    all((ROOT / f).is_file() for f in MANIFEST["files"]) and find_spec("mujoco"),
    "fetch the robot and install requirements",
)
class Physics(unittest.TestCase):
    def test_reset_and_idle(self):
        from env.sim import Tools, Trip

        t = Trip(90, (), 0.002, None)
        self.assertEqual(t.start, Trip(90, (), 0.002, None).start)
        p = Tools(t)
        p.wait(5)
        self.assertLess(max(abs(t.d.qpos[:2])), 0.12)
        self.assertFalse(any(t.game.damage) or t.game.score or p.done or t.gate)

    @unittest.skipUnless(os.getenv("RIDGE_RTX"), "start Isaac Sim camera queue")
    def test_observe(self):
        import numpy as np

        from env.sim import Tools, Trip

        t = Trip(0, (), 0.002, None)
        robot = Tools(t)

        def snapshot():
            pos, vel, seconds = t.d.qpos.copy(), t.d.qvel.copy(), t.game.seconds
            obs = robot.observe()
            np.testing.assert_array_equal(t.d.qpos, pos)
            np.testing.assert_array_equal(t.d.qvel, vel)
            self.assertEqual(t.game.seconds, seconds)
            self.assertEqual(obs["rgb"].shape, (360, 640, 3))
            self.assertEqual(obs["rgb"].dtype, np.uint8)
            self.assertEqual(obs["depth_m"].shape, (360, 640))
            self.assertTrue(np.isfinite(obs["depth_m"]).all())
            self.assertGreater(obs["depth_m"].min(), 0)
            self.assertEqual(len(obs["terrain_deg"]), 3)
            self.assertTrue(
                all(x is None or np.isfinite(x) for x in obs["terrain_deg"])
            )
            self.assertEqual(obs["seconds"], round(seconds, 3))
            self.assertEqual(obs["damage_pct"], t.game.damage)
            self.assertEqual(obs["threat"], ["patrol", "patrol"])
            self.assertEqual(obs["shell_pct"], 100)
            self.assertFalse(obs["rain"])
            self.assertEqual(obs["score"], t.game.score)
            self.assertEqual(obs["station"], robot.station)
            self.assertEqual(obs["load_kg"], robot.load_kg)
            self.assertEqual(obs["height_m"], robot.height)
            self.assertEqual(obs["done"], robot.done)
            return obs

        try:
            self.assertEqual(robot.inspect()["rgb"].shape, (360, 640, 3))
            start = snapshot()
            self.assertTrue(robot.load())
            loaded = snapshot()
            self.assertGreater(loaded["seconds"], start["seconds"])
            self.assertFalse(np.array_equal(start["rgb"], loaded["rgb"]))
            self.assertFalse(np.array_equal(start["depth_m"], loaded["depth_m"]))
            self.assertTrue(any(x is not None for x in loaded["terrain_deg"]))
        finally:
            if t.renderer is not None:
                t.renderer.close()

    @unittest.skipUnless(os.getenv("RIDGE_RTX"), "start Isaac Sim camera queue")
    def test_live_sensor_matches_observation(self):
        import numpy as np

        from env.sim import Tools, Trip

        trip = Trip(3, (), 0.002, None)
        robot = Tools(trip)
        try:
            self.assertTrue(robot.load())
            frame = robot.scan()
            obs = robot.observe()
            for key in ("rotation", "origin", "focal"):
                np.testing.assert_array_equal(frame[key], obs[key])
            self.assertGreater(np.std(frame["rgb"]), 10.0)
            self.assertLess(np.mean(frame["rgb"].max(axis=2) == 0), 0.02)
            self.assertTrue(np.any(frame["depth_m"] > 8))
            # Reconstruct pixels through the calibrated camera at the first gate.
            self.assertAlmostEqual(frame["focal"], 180 / np.tan(np.deg2rad(79 / 2)))
        finally:
            if trip.renderer is not None:
                trip.renderer.close()

    def test_loaded_drive(self):
        from env.sim import Tools, Trip

        t = Trip(48, (), 0.002, None)
        p = Tools(t)
        from policies.plans import choose

        self.assertFalse(t.d.eq_active[5])
        self.assertEqual(p.load_kg, 9.0)
        self.assertTrue(p.load())
        self.assertEqual(p.load_kg, 10.8)
        for body in t.bodies:
            self.assertAlmostEqual(t.m.body_mass[body], 1.8)
        for name in ("tracker1", "tracker2"):
            mask = t.m.geom_bodyid == t.m.body(name).id
            self.assertTrue(any(t.m.geom_contype[mask]))
        for invalid in ({"crest": 0}, {**p.survey(), "center": 100}):
            with self.assertRaises(ValueError):
                p.cross(1, invalid)
        for opt in ({"speed": float("nan")}, {"offset": 0.17}, {"dodge": 2}):
            with self.assertRaises(ValueError):
                p.cross(1, p.survey(), **opt)
        lift = t.game.events[0]
        self.assertEqual(lift["event"], "two_hand_lift")
        for side in ("left", "right"):
            for finger in ("index", "middle", "thumb"):
                self.assertTrue(
                    any(
                        label.startswith(f"{side}_hand_{finger}_")
                        for label in lift["pads"]
                    )
                )
        self.assertLess(max(lift["open_deg"]), 2)
        self.assertGreater(min(lift["closed_deg"]), 18)
        self.assertGreaterEqual(lift["support_s"], 0.20)
        self.assertGreater(min(lift["normal_n"]), 0.5)
        self.assertLess(lift["error_m"], 0.009)
        self.addCleanup(lambda: t.renderer.close() if t.renderer else None)
        scan = p.survey()
        self.assertAlmostEqual(scan["center"], t.plan["bends"][0], delta=0.04)
        self.assertAlmostEqual(scan["crest"], t.plan["paths"][0][0], delta=0.06)
        p.cross(choose(scan["board"]), scan)
        self.assertTrue(t.gate)
        push = next(e for e in t.game.events if e["event"] == "push_gate")
        self.assertRegex(push["link"], "^left_hand_.*_pad$")
        self.assertLess(push["angle_rad"], 0.35)
        self.assertGreaterEqual(
            next(e for e in t.game.events if e["event"] == "opened")["angle_rad"], 0.35
        )
        self.assertFalse(any(t.game.strikes) or p.done)
        self.assertGreater(t.d.qpos[0], 5.0)
        p.dock()
        self.assertFalse(p.collect())
        self.assertTrue(t.d.eq_active.all())
        self.assertFalse(t.game.arrived)
        self.assertEqual(p.station, 1)
        self.assertEqual(t.game.score, 0)
        self.assertGreater(t.work, 0.0)
        self.assertGreater(t.sway, 0.0)

    def test_support(self):
        from env.porter import BIPED
        from env.sim import Tools, Trip

        t = Trip(0, (), 0.002, None)
        support = set()
        step = t.physics

        def check():
            step()
            if t.d.qpos[0] > 0.25:
                contacts = {t.m.geom(k).name for k in t.d.contact.geom.ravel()}
                support.add(
                    tuple(
                        sorted(
                            k
                            for k in contacts
                            if k.endswith("_sole") or k.startswith("tire")
                        )
                    )
                )

        t.physics = check
        self.assertTrue(Tools(t).load())
        self.assertGreater(t.d.qpos[0], 1.45)
        self.assertFalse(t.d.qfrc_applied[:3].any())
        if BIPED:
            for side in ("left", "right"):
                self.assertIn((side + "_sole",), support)
        else:
            self.assertTrue(any(len(parts) == 4 for parts in support))

    def test_bypassing_gate(self):
        from env.sim import Tools, Trip
        from policies.plans import choose

        t = Trip(0, (), 0.002, None)
        p = Tools(t)
        self.addCleanup(lambda: t.renderer.close() if t.renderer else None)
        self.assertTrue(p.load(open_gate=False))
        scan = p.survey()
        p.cross(choose(scan["board"]), scan)
        self.assertEqual(t.game.events[-1]["event"], "gate_bypass")

    def test_one_hand(self):
        from env.sim import Tools, Trip

        t = Trip(60, (), 0.002, None)
        self.assertFalse(Tools(t).load(single=True))
        self.assertFalse(t.d.eq_active[5])
        self.assertEqual(t.game.events[-1]["event"], "missed_load")

    def test_open_fingers(self):
        from env.dispatch import dispatch
        from env.sim import Trip

        t = Trip(404, (), 0.002, None)
        self.assertFalse(dispatch(t, grip=0))
        self.assertFalse(t.d.eq_active[5])

    def test_passive_ladder(self):
        from env.sim import Tools, Trip

        t = Trip(407, (), 0.002, None)
        Tools(t).wait(2)
        self.assertLess(t.deployment[0], 0.002)
        self.assertFalse(t.bridged or t.tipped)
        self.assertFalse(
            any(t.m.geom(i).name.startswith("hill3") for i in range(t.m.ngeom))
        )

    def test_weather_recording(self):
        import json
        from io import StringIO

        from env.sim import Trip

        stream = StringIO()
        t = Trip(406, (), 0.002, stream)
        # Isolated reset inside the rain band, before the first controller tick.
        t.d.qpos[0] = 22.0
        for i in range(5):
            t.d.joint(f"parcel{i}").qpos[0] += 22.0
        t.move("wait")
        t.record()
        self.assertIs(json.loads(stream.getvalue().splitlines()[-1])["rain"], True)

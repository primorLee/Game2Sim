"""The pure detector and recording tests remain active on Python-only CI."""

import unittest
from importlib.util import find_spec

from env.trial import Session, run


@unittest.skipUnless(
    all(find_spec(k) for k in ("pybullet", "stretch_urdf", "numpy")),
    "Install the physics and robot data",
)
class LoadingDock(unittest.TestCase):
    def test_motors_and_contacts(self):
        for plan in ("short_route", "detour_route"):
            obstacles = set()
            lifted = set()

            def inspect(s, obstacles=obstacles, lifted=lifted):
                w = s.world
                rolling = {w.arm.link[n] for n in ("link_left_wheel", "link_right_wheel", "caster_link")}
                for c in w.b.getContactPoints(w.robot):
                    # Floor contact is intended for wheels only. All other links are checked.
                    if c[2] == w.floor and c[3] in rolling:
                        continue
                    if c[2] not in w.parts.values() and c[9] > 0.05:
                        obstacles.add((c[3], c[2]))
                for name, body in w.parts.items():
                    if w.b.getBasePositionAndOrientation(body)[0][2] > 0.115 and w.arm.grip(body):
                        lifted.add(name)

            result = run(plan, 0, count=1, observe=inspect)
            self.assertFalse(obstacles)
            self.assertEqual(lifted, {"box_1"})
            self.assertTrue(result["completed"])
            events = [e["event"] for e in result["events"]]
            self.assertEqual(events.count("two_finger_lift"), 1)
            self.assertEqual(events.count("delivered"), 1)
            self.assertEqual(events.count("turn"), 4 if plan == "detour_route" else 0)

    def test_tool_limits(self):
        with Session(2, count=1) as s:
            for action in [
                ("lift", 1.2),
                ("reach", 0.53),
                ("fingers", 0.68),
                ("turn", 3.25),
                ("drive", 4.0),
                ("arrive",),
            ]:
                with self.assertRaises(ValueError):
                    s.advance(*action)
            self.assertEqual(s.game.tick, 0)

    def test_yaw_and_finger_joints_exist(self):
        with Session(3, count=1) as s:
            w = s.world
            self.assertTrue(
                {
                    "joint_lift",
                    "joint_arm_l3",
                    "joint_wrist_yaw",
                    "joint_left_wheel",
                    "joint_gripper_finger_right",
                }
                <= w.arm.joint.keys()
            )
            self.assertIn("camera_color_optical_frame", w.arm.link)

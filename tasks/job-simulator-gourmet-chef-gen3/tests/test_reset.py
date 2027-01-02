"""Needs MuJoCo and the robot in downloads/. The scene at the start of a round."""

import importlib.util
import unittest

from env import layout as L
from env import world as W

HAVE = importlib.util.find_spec("mujoco") is not None and W.ARM.exists()


@unittest.skipUnless(HAVE, "needs mujoco and python env/fetch_assets.py")
class Reset(unittest.TestCase):
    def test_nothing_touches_at_start_and_food_rests(self):
        from env.trial import Task

        for seed in (0, 7):
            task = Task(seed)
            sim = task.sim
            robot_contacts = [c for c in sim.data.contact[:sim.data.ncon]
                              if sim.model.geom_bodyid[c.geom1] in sim.robot_bodies or sim.model.geom_bodyid[c.geom2] in sim.robot_bodies]
            self.assertEqual(robot_contacts, [])
            start = {n: sim.food_pos(n) for n in sim.food}
            for _ in range(100):
                task.skills.tick()
            for n in sim.food:
                self.assertLess(abs(sim.food_pos(n) - start[n]).max(), 0.005, n)
            self.assertEqual(task.game.events, [])

    def test_pressing_the_stove_button_switches_it_on(self):
        from env.trial import Task

        task = Task(1)
        task.skills.go(L.all_stands(task.layout)["stove:button"])
        task.skills.press(*L.STOVE_BUTTON)
        self.assertTrue(task.game.stove_on)
        self.assertEqual([e["event"] for e in task.game.events], ["pressed", "stove_on"])


    def test_held_just_above_the_hot_griddle_does_not_cook(self):
        """Heat needs contact: a patty held 5 mm over the griddle stays raw (review finding)."""
        from env.trial import Task

        task = Task(2)
        sk = task.skills
        stands = L.all_stands(task.layout)
        sk.go(stands["stove:button"])
        sk.press(*L.STOVE_BUTTON)
        sk.go(stands["pantry:patty"])
        self.assertTrue(sk.pick("patty"))
        sk.tuck()
        sk.go(stands["stove:griddle"])
        tcp, _ = task.sim.tcp()
        below = tcp[2] - (task.sim.food_pos("patty")[2] - L.half_height("patty"))   # how far the foot of the patty hangs below the finger point, as it sits in this hand
        z = L.COUNTER_Z + L.GRIDDLE_T + 0.005 + below
        yaw = task.sim.base_pose()[2] + 1.5708
        sk.move_hand([L.GRIDDLE[0], L.GRIDDLE[1], z], yaw, speed=0.06)
        sk.wait(40)
        self.assertTrue(task.game.stove_on)
        self.assertEqual(task.game.doneness["patty"], "raw")
        self.assertNotIn("cooked", [e["event"] for e in task.game.events])

    def test_gripping_a_plated_item_takes_it_off_the_tray(self):
        """An item that the fingers hold again no longer counts as on the tray (review finding)."""
        from env.trial import Task

        task = Task(3)
        sk = task.skills
        stands = L.all_stands(task.layout)
        sk.go(stands["pantry:bun"])
        self.assertTrue(sk.pick("bun"))
        sk.tuck()
        sk.go(stands["pass:spot1"])
        sk.place("bun", L.TRAY[0], L.TRAY_SPOTS[1], L.COUNTER_Z + L.TRAY[4])
        sk.wait(0.5)
        self.assertIn("bun", task.game.on_tray)
        # close the hand around it again, without lifting it
        c = task.sim.food_pos("bun")
        hz = L.half_height("bun")
        yaw = task.sim.base_pose()[2] + 1.5708
        sk.open(0.3)
        sk.move_hand([c[0], c[1], c[2] + hz + 0.12], yaw, speed=0.3)
        sk.move_hand([c[0], c[1], c[2] + hz - 0.016], yaw, speed=0.1)
        sk.close()
        self.assertNotIn("bun", task.game.on_tray)
        self.assertIn("taken_off_tray", [e["event"] for e in task.game.events])


if __name__ == "__main__":
    unittest.main()

"""Short pieces of a round in the simulator. They skip themselves where MuJoCo or the model of the robot is missing, as in the first check on GitHub."""

import unittest

from env import layout as lay
from env.rules import Game

try:
    import mujoco
    import numpy as np
    from env import arms
    from env.world import World

    MISSING = None if all((arms.DOWNLOADS / folder).is_dir() for folder in arms.this_robot().folders) else "the model of the robot is missing, run env/get_robot.py"
except ImportError as fault:
    MISSING = str(fault)


def level_of(seed):
    plan = lay.layout_of(seed)
    return World(plan, Game(plan["travellers"]))


def call(level):
    """Sounds the horn and waits until the papers lie on the desk."""
    run(level, level.robot.arrive())
    run(level, level.robot.call_next())
    return run(level, level.robot.until(level.at_desk, 25))


def run(level, skill, most_s=40):
    """Lets one skill run to its end and calls back after every control step."""
    for _ in range(round(most_s / 0.02)):
        try:
            next(skill)
        except StopIteration as done:
            return done.value
        level.step()
    raise AssertionError("the skill did not end")


@unittest.skipIf(MISSING, MISSING)
class Desk(unittest.TestCase):
    def test_same_seed_same_start(self):
        self.assertEqual(level_of(7).start(), level_of(7).start())
        self.assertNotEqual(level_of(7).start(), level_of(8).start())

    def test_the_second_paper_can_be_read_only_after_the_passport_is_lifted_off(self):
        level = level_of(1)
        seen = []
        level_step = level.step

        def step():
            level_step()
            x, y, z, turn = level.pose_of("passport")
            px, py, pz, pturn = level.pose_of("paper")
            if z - pz < 0.008 and lay.covered((x, y, turn), (px, py, pturn)) == 45:
                seen.append(max(level.sees(camera, "paper", sharp=0) for camera in ("desk", "robot/wrist")))

        level.step = step
        call(level)
        self.assertIsNone(level.read("paper"))
        self.assertEqual(level.read("passport"), level.game.travellers[0]["passport"])
        self.assertEqual(run(level, level.robot.look_below()), level.game.travellers[0]["paper"])
        self.assertIsNone(level.read("paper"))  # the passport lies on it again
        self.assertGreater(len(seen), 50)
        self.assertEqual(max(seen), 0.0)
        self.assertIn("paper_uncovered", [e["event"] for e in level.game.events])

    def test_papers_without_a_stamp_come_back(self):
        level = level_of(1)
        call(level)
        run(level, level.robot.hand_back())
        self.assertEqual(level.game.events[-1]["event"], "papers_refused")
        self.assertEqual(level.game.turn, 0)
        self.assertTrue(run(level, level.robot.until(level.at_desk, 10)))

    def test_a_stamp_beside_the_visa_page_does_not_count(self):
        level = level_of(1)
        call(level)
        true_pose = level.pose_of
        level.pose_of = lambda paper: (lambda x, y, z, turn: (x, y + 0.02, z, turn))(*true_pose(paper))  # the robot aims 20 mm too far to the left
        run(level, level.robot.stamp("green"))
        self.assertEqual(level.game.events[-1]["event"], "stamp_missed")
        self.assertEqual(level.game.stamps, set())

    def test_nobody_comes_without_the_horn(self):
        level = level_of(1)
        run(level, level.robot.until(level.at_desk, 20))
        self.assertEqual(level.game.events, [])
        self.assertIsNone(level.read("passport"))
        self.assertTrue(call(level))
        self.assertEqual([e["event"] for e in level.game.events], ["called", "papers_arrive"])

    def test_the_arm_at_rest_hides_nothing_from_the_camera_above(self):
        """The bulletin, the rule book, the clock, and the passport, seen from below the ceiling."""
        level = level_of(1)
        call(level)
        m, d = level.model, level.data
        eye = d.cam_xpos[m.camera("desk").id]
        robot = {g for g in range(m.ngeom) if level.body_of[g] in ("fingers", "robot")}
        for x, y in [(x, y) for x in (0.36, 0.41, 0.47, 0.54, 0.63) for y in (0.30, 0.385, 0.47)] + [(0.318, 0.425), (0.51, -0.05), (0.51, 0.05)]:
            hit = np.zeros(1, np.int32)
            way = np.array([x, y, 0.003]) - eye
            mujoco.mj_ray(m, d, eye, way, np.array([1, 1, 1, 1, 0, 1], np.uint8), 1, -1, hit)
            self.assertNotIn(int(hit[0]), robot, (x, y))


if __name__ == "__main__":
    unittest.main()

"""Short pieces of a round in the simulator. They skip themselves where MuJoCo or the model of the robot is missing, as in the first check on GitHub."""

import unittest

from env import layout as lay
from env.rules import Game

try:
    import mujoco  # noqa: F401
    from env.scene import ROBOT
    from env.world import World

    MISSING = None if ROBOT.is_file() else "the model of the robot is missing, run env/get_robot.py"
except ImportError as fault:
    MISSING = str(fault)


def level_of(seed):
    plan = lay.layout_of(seed)
    return World(plan, Game(plan["today"], plan["travellers"]))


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

    def test_the_permit_can_be_read_only_after_the_passport_is_lifted_off(self):
        level = level_of(1)
        seen = []
        level_step = level.step

        def step():
            level_step()
            x, y, z, turn = level.pose_of("passport")
            px, py, pz, pturn = level.pose_of("permit")
            if z - pz < 0.008 and lay.covered((x, y, turn), (px, py, pturn)) == 45:
                seen.append(max(level.sees(camera, "permit", sharp=0) for camera in ("desk", "robot/wrist")))

        level.step = step
        run(level, level.robot.until(level.at_desk, 10))
        self.assertIsNone(level.read("permit"))
        self.assertEqual(level.read("passport"), level.game.travellers[0]["passport"])
        self.assertEqual(run(level, level.robot.look_below()), level.game.travellers[0]["permit"])
        self.assertIsNone(level.read("permit"))  # the passport lies on it again
        self.assertGreater(len(seen), 50)
        self.assertEqual(max(seen), 0.0)
        self.assertIn("permit_uncovered", [e["event"] for e in level.game.events])

    def test_papers_without_a_stamp_come_back(self):
        level = level_of(1)
        run(level, level.robot.until(level.at_desk, 10))
        run(level, level.robot.hand_back())
        self.assertEqual(level.game.events[-1]["event"], "papers_refused")
        self.assertEqual(level.game.turn, 0)
        self.assertTrue(run(level, level.robot.until(level.at_desk, 10)))

    def test_a_stamp_beside_the_visa_page_does_not_count(self):
        level = level_of(1)
        run(level, level.robot.until(level.at_desk, 10))
        true_pose = level.pose_of
        level.pose_of = lambda paper: (lambda x, y, z, turn: (x, y + 0.02, z, turn))(*true_pose(paper))  # the robot aims 20 mm too far to the left
        run(level, level.robot.stamp("green"))
        self.assertEqual(level.game.events[-1]["event"], "stamp_missed")
        self.assertEqual(level.game.stamps, set())


if __name__ == "__main__":
    unittest.main()

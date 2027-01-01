"""Opening is an independent physical action. Reset and hovering cannot earn it."""
import importlib.util
import unittest

from env.rules import Puzzle


class CoverRules(unittest.TestCase):
    def test_capacity_alone_does_not_finish_behind_a_closed_cover(self):
        game = Puzzle(["memo"])
        game.valid.add("memo")
        game.finish()
        self.assertEqual(game.outcome, "playing")
        game.opened = True
        game.finish()
        self.assertEqual(game.outcome, "complete")


@unittest.skipUnless(importlib.util.find_spec("pybullet"), "Install PyBullet for CPU replay")
class CoverMotion(unittest.TestCase):
    def test_push_requires_finger_contact(self):
        from env.trial import Session
        forces = []

        def inspect(session):
            w = session.world
            forces.extend(c[9] for c in w.b.getContactPoints(w.robot, w.lid) if c[3] in (3, 4))

        with Session(4201, observe=inspect) as session:
            session.advance("travel", 0, -.572)  # pass over, without engagement
            self.assertAlmostEqual(session.world.cover_position(), 0., places=5)
            self.assertFalse(session.game.opened)
            self.assertFalse(forces)
            session.advance("open")
            self.assertGreater(max(forces), .1)
            self.assertGreater(session.world.cover_position(), .38)
            self.assertTrue(session.game.opened)
            self.assertEqual(sum(e["event"] == "opened" for e in session.game.events), 1)

"""The native KUKA planning clone cannot reset the task's physical world."""
import unittest
from importlib.util import find_spec
@unittest.skipUnless(find_spec("pybullet"),"needs native PyBullet")
class PlanningClient(unittest.TestCase):
 def test_ik_never_changes_actual_robot_or_scene_state(self):
  from env.room import Room,ARM,FINGERS
  from env import softface
  a=Room(101)
  try:
   self.assertNotEqual(a.id,a.planning_client)
   def actual():
    return (a.steps,a.game.t,a.game.score,
            a.call("getJointStates",a.hand,list(ARM)+list(FINGERS)),
            tuple(a.call("getBasePositionAndOrientation",b) for b in a.parts),
            softface.read_nodes(a),softface.read_velocities(a))
   before=actual()
   q=a.ik((-.0654,-.1189,.115))
   self.assertEqual(before,actual())
   self.assertEqual(len(q),len(ARM))
   self.assertTrue(all(lo<=v<=hi for lo,hi,v in zip(a.lower,a.upper,q)))
  finally:a.close()

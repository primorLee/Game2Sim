import unittest,importlib.util
from env.scene import build_layout,describe
class TestReset(unittest.TestCase):
 def test_layouts(self):
  self.assertEqual(build_layout(4),build_layout(4));self.assertNotEqual(build_layout(4),build_layout(5))
  for i in range(160):self.assertEqual(describe(i)["problems"],[])
 @unittest.skipUnless(importlib.util.find_spec("mujoco"),"physics dependency not installed")
 def test_reset_and_force(self):
  from env.physics import FieldRobot
  a,b=FieldRobot(2),FieldRobot(2);self.assertEqual(a.start,b.start)
  a.data.ctrl[0]=1.02;a.mj.mj_forward(a.model,a.data)
  self.assertAlmostEqual(float(a.data.actuator_force[0]),700.,places=6);a.close();b.close()

 @unittest.skipUnless(importlib.util.find_spec("mujoco"),"physics dependency not installed")
 def test_native_robot_identity(self):
  from env.physics import FieldRobot
  g=FieldRobot(2)
  try:
   for name in ['joint_x','joint_y','joint_th']+[f'joint_{i}' for i in range(1,8)]: self.assertGreaterEqual(g.model.joint(name).id,0)
   for name in ('left_pad1','right_pad1'): self.assertGreaterEqual(g.model.geom(name).id,0)
   for name in ('base','wrist'): self.assertGreaterEqual(g.model.camera(name).id,0)
  finally: g.close()

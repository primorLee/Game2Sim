import importlib.util,unittest
from env.layout import coordinates,describe
class Layout(unittest.TestCase):
 def test_160_layouts(self):
  self.assertEqual(coordinates(81),coordinates(81))
  self.assertNotEqual(coordinates(81),coordinates(82))
  self.assertTrue(all(not describe(s)["problems"] for s in range(160)))
@unittest.skipUnless(importlib.util.find_spec("pybullet"),"physics dependency not installed")
class Physics(unittest.TestCase):
 def test_retainer_physical_guard(self):
  from env.workshop import Workshop
  from policies.plans import HOVER,press,bonnet,retainer
  a=Workshop(81)
  try:
   press(a,"submit");self.assertTrue(a.game.order_accepted)
   a.move(0.,-.16,.35)
   bonnet(a,True);self.assertTrue(a.mech.open_enough());self.assertTrue(a.hood_opened)
   x,y,z=a.pos(a.lid)
   a.move(x,y,.46);a.move(x,y,z+.034);a.grip(True,4.);a.move(x,y,z+.052);a.wait(.15)
   self.assertIsNotNone(a.lid_constraint)
   self.assertLess(a.pos(a.lid)[2],.135)
   a.grip(False);a.move(x,y,.46);retainer(a,"left",True)
   self.assertIsNotNone(a.lid_constraint)
   retainer(a,"right",True);self.assertIsNone(a.lid_constraint)
   a.move(x,y,HOVER);a.move(x,y,z+.034);a.grip(True);a.move(x,y,HOVER)
   self.assertGreater(a.pos(a.lid)[2],.24)
  finally:a.close()
 def test_articulated_robot(self):
  from env.workshop import Workshop,ARM_JOINTS,FINGERS,EE
  from policies.plans import HOVER
  import pybullet as p,math
  a=Workshop(81)
  try:
   self.assertEqual(a.call("getJointInfo",a.tool,EE)[12],b"panda_grasptarget")
   for j in ARM_JOINTS:self.assertEqual(a.call("getJointInfo",a.tool,j)[2],p.JOINT_REVOLUTE)
   for j in FINGERS:self.assertEqual(a.call("getJointInfo",a.tool,j)[2],p.JOINT_PRISMATIC)
   old=a.joints()[:len(ARM_JOINTS)];base=a.pos(a.tool)
   x,y=a.xy["left"];a.move(x,y,HOVER)
   self.assertGreater(sum(abs(q-r) for q,r in zip(old,a.joints())),.1)
   self.assertLess(math.dist(a.ee(),(x,y,HOVER)),.014)
   self.assertEqual(base,a.pos(a.tool))
  finally:a.close()
 def test_hover_not_press(self):
  from env.workshop import Workshop
  from policies.plans import HOVER
  a=Workshop(81)
  try:
   x,y=a.xy["left"];a.move(x,y,HOVER);a.grip(True);a.wait(.3)
   self.assertTrue(a.game.locked["left"]);self.assertEqual(a.game.score,0)
  finally:a.close()
 def test_camera_contract(self):
  from env.workshop import Workshop
  import base64,io
  from PIL import Image
  a=Workshop(81)
  try:
   b=a.observe();self.assertNotIn("poses",b);self.assertEqual(set(b["inventory_condition_pct"].values()),{48,92})
   for i in b["images_jpeg_base64"].values():Image.open(io.BytesIO(base64.b64decode(i))).verify()
  finally:a.close()

 def test_contact_rate_ceiling(self):
  from env.workshop import Workshop,HARDWARE_SPEED
  from policies.plans import press,bonnet,retainer
  a=Workshop(81)
  try:
   press(a,"submit");self.assertTrue(a.game.order_accepted)
   a.move(0.,-.16,.35)
   bonnet(a,True);retainer(a,"left",True);self.assertFalse(a.game.locked["left"])
   m=a.speed_audit();self.assertGreater(m["measured_solver_ticks_including_settle"],100)
   self.assertEqual(m["beyond_manufacturer_limits_counts"],[0]*len(HARDWARE_SPEED))
   self.assertTrue(all(v<=h+1e-9 for v,h in zip(m["actual_joint_speed_peak_rad_or_m_s"],HARDWARE_SPEED)))
   self.assertFalse(any(m["motor_effort_beyond_counts"]))
  finally:a.close()

 def test_native_mechanisms_contract(self):
  from env.workshop import Workshop
  import pybullet as p
  a=Workshop(81)
  try:
   self.assertEqual(a.call("getJointInfo",a.mech.ids["hood"],0)[2],p.JOINT_REVOLUTE)
   for k in ("left","right"):
    self.assertEqual(a.call("getJointInfo",a.mech.ids[k],0)[2],p.JOINT_PRISMATIC)
   self.assertTrue(a.mech.closed_enough())
   self.assertTrue(all(a.game.locked.values()))
   a.wait(0.3);self.assertEqual(a.game.score,0)
  finally:a.close()

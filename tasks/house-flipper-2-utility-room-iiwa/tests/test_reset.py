import unittest
from importlib.util import find_spec
from env.layout import describe
class Layout(unittest.TestCase):
 def test_layout_160(self):
  for s in range(160):self.assertEqual(describe(s)["problems"],[],s)
 def test_seed_repeat(self):
  self.assertEqual(describe(101),describe(101));self.assertNotEqual(describe(101),describe(102))
@unittest.skipUnless(find_spec("pybullet"),"needs pybullet")
class Physics(unittest.TestCase):
 def test_win_lose_and_rule_off(self):
  from env.trial import run
  w=run("win",101);l=run("lose",101);o=run("lose",101,["requested_finish"]);s=run("shortcut",101)
  self.assertEqual([x["completed"] for x in (w,l,o,s)],[True,False,True,False])
  self.assertEqual([x["benchmark_score"] for x in (w,l,o,s)],[100,round(7*100./11,6),100,0])
  self.assertTrue(any(e["event"]=="dust_zone_vacuumed" for e in w["events"]));self.assertTrue(any(e["event"]=="dust_zone_vacuumed" for e in l["events"]));self.assertFalse(any(e["event"]=="dust_zone_vacuumed" for e in s["events"]))
  self.assertEqual(w["start"],l["start"]);self.assertEqual(w["start"],o["start"]);self.assertEqual(w["start"],s["start"])
 def test_idle_and_reset(self):
  from env.room import Room
  a=Room(103);b=Room(103)
  try:
   self.assertEqual(a.start,b.start);a.wait(1)
   self.assertEqual(a.game.goals,0)
   for tag,pose in a.start["poses"].items():
    body=next(k for k,v in a.parts.items() if v==tag)
    self.assertLess(sum((x-y)**2 for x,y in zip(pose,a.pos(body)))**.5,.002)
  finally:a.close();b.close()
 def test_contact_and_hover(self):
  from env.room import Room
  from policies.plans import pickup,sweep
  a=Room(104)
  try:
   pickup(a,a.tools["cloth"]);sweep(a,"stain0",False);self.assertFalse(a.game.stains)
   sweep(a,"stain0");self.assertEqual(a.game.stains,{0})
  finally:a.close()

 def test_named_robot_and_no_contact_submit(self):
  from env.room import Room,ARM,FINGERS,EE
  import pybullet as p
  a=Room(101)
  try:
   names=[a.call("getJointInfo",a.hand,i)[1].decode("ascii") for i in ARM]
   self.assertEqual(names,['lbr_iiwa_joint_'+str(i+1) for i in ARM])
   self.assertEqual([a.call("getJointInfo",a.hand,i)[2] for i in ARM],[p.JOINT_REVOLUTE]*len(ARM))
   self.assertEqual([a.call("getJointInfo",a.hand,i)[2] for i in FINGERS],[p.JOINT_PRISMATIC]*2)
   self.assertEqual(a.call("getJointInfo",a.hand,EE)[12].decode("ascii"),"panda_grasptarget")
   x,y=a.layout["submit"];a.move(x,y,.16);a.wait(.2)
   self.assertFalse(a.game.ended)
   self.assertGreater(a.call("getJointState",a.button,0)[0],-.007)
   from policies.plans import submit
   submit(a)
   self.assertTrue(a.game.ended)
   self.assertLess(a.call("getJointState",a.button,0)[0],-.007)
   self.assertTrue(any(e["event"]=="submit_button" for e in a.game.events))
   self.assertFalse(a.game.completed)
  finally:a.close()

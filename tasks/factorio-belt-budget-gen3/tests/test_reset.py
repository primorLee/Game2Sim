import importlib.util
import unittest
from env.layout import coordinates,describe,HOVER,SELECTOR
from env.trial import run

class LayoutTest(unittest.TestCase):
    def test_clearances_and_seeded_offsets(self):
        self.assertEqual(coordinates(41),coordinates(41))
        self.assertNotEqual(coordinates(41),coordinates(42))
        for seed in range(160):
            self.assertEqual(describe(seed)["problems"],[])

@unittest.skipUnless(importlib.util.find_spec("pybullet"),"install the simulator for physics tests")
class PhysicalTest(unittest.TestCase):
    def assert_only_native_hand_sync(self,a):
        import pybullet as p
        from env.panda import FINGERS
        self.assertEqual(a.call("getNumConstraints"),1)
        constraint=a.call("getConstraintInfo",a.call("getConstraintUniqueId",0))
        parent,parent_link,child,child_link,kind=constraint[:5]
        self.assertEqual((parent,child,kind),(a.tool,a.tool,p.JOINT_GEAR))
        self.assertEqual({parent_link,child_link},set(FINGERS))
        self.assertNotIn(parent,a.items)
        self.assertNotIn(child,a.items)

    def test_idle_stable_and_same_seed_same_start(self):
        from env.factory import Factory
        a,b=Factory(41),Factory(41)
        try:
            self.assertEqual(a.start,b.start)
            before={k:a.pos(k) for k in a.items}
            a.wait(2)
            self.assertEqual(a.game.score,0)
            self.assertFalse(a.game.produced)
            self.assertTrue(all(abs(c-d)<.001 for i,j in zip(before.values(),[a.pos(k) for k in before])
                                for c,d in zip(i,j)))
        finally:
            a.close()
            b.close()

    def test_empty_grasp_and_hover_do_not_feed_machine(self):
        from env.factory import Factory
        a=Factory(41)
        try:
            x,y=a.xy["ore"]
            a.move(x,y,HOVER)
            a.grip(True)
            a.grip(False)
            a.wait(1)
            self.assertEqual(a.game.store["ore"],0)
            self.assertEqual(len(a.items),7)
        finally:
            a.close()

    def test_public_camera_contract_and_actual_friction_grasp(self):
        from env.factory import Factory
        a=Factory(41)
        try:
            before=a.observe()
            self.assertEqual(set(before["images_jpeg_base64"]),{"overview","wrist"})
            self.assertNotIn("items",before)
            self.assertNotIn("seed",before)
            b=next(x for x,y in a.items.items() if y["origin"]=="ore0")
            x,y,z=a.pos(b)
            a.move(x,y,HOVER)
            a.move(x,y,z)
            a.grip(True)
            a.move(x,y,HOVER)
            self.assertGreater(a.pos(b)[2],.19)
            self.assert_only_native_hand_sync(a)
            a.grip(False)
            a.wait(.75)
            self.assertLess(a.pos(b)[2],.079)
        finally:
            a.close()

    def test_recipe_selector_requires_measured_press(self):
        from env.factory import Factory
        from policies.plans import configure
        a=Factory(41)
        try:
            x,y=SELECTOR
            a.move(x+.027,y,HOVER)
            a.grip(True)
            a.wait(.2)
            self.assertFalse(a.game.belt_configured)
            configure(a)
            self.assertTrue(a.game.belt_configured)
            hits=[e for e in a.game.events if e["event"]=="selector_pressed"]
            self.assertEqual(len(hits),1)
            self.assertGreater(hits[0]["deflection_m"],.009)
            self.assertGreaterEqual(hits[0]["contact_s"],.06)
            a.wait(.2)
            self.assertGreater(a.call("getJointState",a.selector,0)[0],-.002)
        finally:
            a.close()

    def test_named_articulated_arm(self):
        import pybullet as p
        from env.factory import Factory
        from env.panda import ARM,FINGERS
        a=Factory(41)
        try:
            self.assertIn(b"kinova_gen3",a.call("getBodyInfo",a.tool)[1].lower())
            self.assertTrue(all(a.call("getJointInfo",a.tool,j)[2]==p.JOINT_REVOLUTE for j in ARM))
            self.assertTrue(all(a.call("getJointInfo",a.tool,j)[2]==p.JOINT_PRISMATIC for j in FINGERS))
            q0=[q[0] for q in a.robot.joints()]
            x,y=a.xy["ore0"]
            a.move(x,y,HOVER)
            q1=[q[0] for q in a.robot.joints()]
            self.assertGreater(sum(abs(x-y) for x,y in zip(q0[:len(ARM)],q1[:len(ARM)])),.2)
            self.assert_only_native_hand_sync(a)
        finally:a.close()

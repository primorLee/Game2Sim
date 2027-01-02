import importlib.util
import unittest
from env.scene import build_layout,describe,YROWS
from env.trial import run


class Reset(unittest.TestCase):
    def test_deterministic_and_varied(self):
        a=build_layout(2)
        self.assertEqual(a,build_layout(2))
        self.assertNotEqual(a,build_layout(3))
        self.assertEqual(set(a["manifest"]),set(range(6)))
        self.assertEqual({round(a["receiving"][sku][1]-YROWS[index],1)
                          for index,sku in enumerate(a["manifest"])},{0.0})
        for seed in range(160):
            d=describe(seed)
            self.assertEqual(d["objects"],6)
            self.assertEqual(d["problems"],[])

    @unittest.skipUnless(importlib.util.find_spec("mujoco"),"the upstream static job has no simulator")
    def test_physics_reset_is_same_before_action(self):
        from env.market import Market
        a=Market(2)
        start=a.start
        a.close()
        del a
        b=Market(2)
        try:
            self.assertEqual(start,b.start)
            self.assertFalse(b.last_hold)
            self.assertEqual(b.rule.seconds,0.0)
        finally:
            b.close()

    @unittest.skipUnless(importlib.util.find_spec("mujoco"),"the upstream static job has no simulator")
    def test_empty_scanner(self):
        result=run("empty_scanner",0)
        self.assertFalse(result["completed"])
        self.assertEqual(result["source_score"],0.0)
        self.assertNotIn("checkout_paid",[e["event"] for e in result["events"]])

    @unittest.skipUnless(importlib.util.find_spec("mujoco"),"the upstream static job has no simulator")
    def test_wrong_slot(self):
        result=run("wrong_slot",0)
        events=[e["event"] for e in result["events"]]
        self.assertIn("grip_contact",events)
        self.assertNotIn("shelf_stocked",events)

    @unittest.skipUnless(importlib.util.find_spec("mujoco"),"the upstream static job has no simulator")
    def test_motor_force_is_clipped_even_at_stall(self):
        from env.market import Market
        sim=Market(2)
        try:
            self.assertTrue(all(sim.model.actuator_forcelimited))
            expected={**{f"customer_{i}_{a}_cmd":160. for i in range(2) for a in ("x","y")},"base_x_cmd":175.,"base_y_cmd":175.,"base_yaw_cmd":18.,
                      "torso_lift_joint_position":500.,
                      **{f"arm_position_{i}_position":v for i,v in enumerate((43.,43.,26.,26.,3.,6.6,6.6),1)},
                      "gripper_left_finger_position":5.197,"gripper_right_finger_position":5.197,
                      "head_1_joint_position":5.197,"head_2_joint_position":5.197}
            # Validate every assembled native actuator against its declared
            # OEM/task force envelope, by exact native name rather than
            # relying on the upstream XML ordering of torso versus arm.
            actual={sim.mj.mj_id2name(sim.model,sim.mj.mjtObj.mjOBJ_ACTUATOR,i):
                    tuple(sim.model.actuator_forcerange[i].tolist()) for i in range(sim.model.nu)}
            self.assertEqual(actual,{k:(-v,v) for k,v in expected.items()})
            base_x=sim.model.actuator("base_x_cmd").id
            sim.data.ctrl[base_x]=1.02
            sim.mj.mj_forward(sim.model,sim.data)
            self.assertAlmostEqual(float(sim.data.actuator_force[base_x]),175.0,places=6)
        finally:
            sim.close()

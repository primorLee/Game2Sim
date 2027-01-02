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
            self.assertEqual(sim.model.actuator_forcerange[:,1].tolist(),[285,285,30]+[38]*4+[9]*3+[.42]*16+[160]*4)
            sim.data.ctrl[0]=1.02
            sim.mj.mj_forward(sim.model,sim.data)
            self.assertAlmostEqual(float(sim.data.actuator_force[0]),285.0,places=6)
        finally:
            sim.close()

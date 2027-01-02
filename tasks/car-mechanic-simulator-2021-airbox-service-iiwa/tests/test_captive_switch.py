"""Native diagnostic only: actual constrained spring travel, no gameplay cheat."""
import importlib.util,unittest
class CaptiveSwitch(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('pybullet'),'optional native simulator absent')
    def test_native_travel_under_two_force_directions(self):
        import pybullet as p
        from env.workshop import Workshop
        from env import physical_switch as sw
        a=Workshop(81)
        try:
            for tag,b in a.buttons.items():
                info=a.call('getJointInfo',b,0)
                self.assertEqual(info[2],p.JOINT_PRISMATIC);self.assertEqual(info[8:10],(sw.LOWER,sw.UPPER))
                for f in (-10.,10.):
                    for _ in range(96):
                        a.call('applyExternalForce',b,0,(0,0,f),(0,0,0),p.LINK_FRAME);a.call('stepSimulation')
                    q=a.call('getJointState',b,0)[0]
                    self.assertLessEqual(q,sw.UPPER+sw.SOLVER_POSITION_TOL)
                    self.assertGreaterEqual(q,sw.LOWER-sw.SOLVER_POSITION_TOL)
                for _ in range(120):a.call('stepSimulation')
                self.assertLess(abs(a.call('getJointState',b,0)[0]),.001)
            audit=a.speed_audit()['physical_switches']['controls']
            self.assertTrue(all(v['min_travel_m']<-.008 and not any(v[k] for k in ('position_violation_ticks','rate_violation_ticks','spring_motor_effort_violation_ticks')) for v in audit.values()),audit)
            self.assertFalse(a.game.order_accepted);self.assertEqual(a.game.score,0);self.assertEqual(a.game.credits,100)
        finally:a.close()

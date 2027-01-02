"""Pure unit logic; does not stand in for actual native trial evidence."""
import importlib.util,unittest
from env.day_rules import DayRules,DAY_SECONDS

class DayState(unittest.TestCase):
    def test_closed_then_open_clock(self):
        g=DayRules();g.tick(12)
        self.assertEqual(g.day_clock,'08:00')
        self.assertFalse(g.scan(0));self.assertTrue(g.toggle_open())
        g.tick(12+DAY_SECONDS)
        self.assertEqual(g.day_clock,'21:00')
    def test_ready_customer_and_open_required(self):
        g=DayRules();g.stock(0,0);self.assertFalse(g.scan(0))
        g.toggle_open();self.assertFalse(g.scan(0))
        g.customer_ready.add(0);self.assertTrue(g.scan(0));self.assertTrue(g.confirm_payment())
    def test_closed_day_ledger_only_after_actual_stage_state(self):
        g=DayRules();g.toggle_open()
        for i in range(6):g.stock(i,i)
        g.customer_ready.update((0,5));g.scan(0);g.confirm_payment();g.scan(5);g.confirm_payment()
        self.assertFalse(g.toggle_open());self.assertFalse(g.completed)
        g.tick(DAY_SECONDS);self.assertFalse(g.toggle_open())
        g.customer_exited.update((0,5));self.assertTrue(g.toggle_open());self.assertTrue(g.completed)
        ledger=[e for e in g.events if e['event']=='day_ledger'][0]
        self.assertEqual((ledger['gross_cents'],ledger['net_cents']),(948,328))
    def test_urgent_rule_only_departs_not_end_of_day(self):
        g=DayRules();g.toggle_open();g.tick(155);self.assertEqual(g.departed,{0});self.assertFalse(g.over)
        g=DayRules(('urgent_customer_deadline',));g.toggle_open();g.tick(155);self.assertEqual(g.departed,set());self.assertFalse(g.over)

@unittest.skipUnless(importlib.util.find_spec('mujoco') and importlib.util.find_spec('PIL'),'native simulator deps required')
class NativeDaySign(unittest.TestCase):
    def test_actual_sign_contact_and_bounded_motion(self):
        from env.market import Market
        from policies.plans import sign_press
        m=Market(0)
        try:
            sign_press(m);self.assertTrue(m.rule.opened)
            events=[e for e in m.rule.events if e['event']=='day_sign_physically_pressed']
            self.assertTrue(events)
            self.assertGreaterEqual(events[0]['travel_m'],.010)
            self.assertLessEqual(m.day.peak_travel,.0182)
            self.assertLessEqual(m.day.peak_excursion,.0002)
            self.assertGreaterEqual(events[0]['contact_n'],.35)
            self.assertGreaterEqual(events[0]['dwell_s'],.064)
        finally:m.close()

import unittest
from env.rules import MarketRules, URGENT_DEADLINE, TIME_LIMIT


class Rules(unittest.TestCase):
    def test_stock_is_correct_label_and_once(self):
        g=MarketRules()
        self.assertFalse(g.stock(0,1))
        self.assertTrue(g.stock(0,0))
        self.assertFalse(g.stock(0,0))
        self.assertEqual(g.stocked,{0})

    def test_payout_requires_shelving(self):
        g=MarketRules()
        self.assertFalse(g.scan(0))
        self.assertEqual(g.receipts_cents,0)
        self.assertEqual(g.events[-1]["event"],"direct_scan_blocked")
        g.stock(0,0)
        self.assertTrue(g.scan(0))
        self.assertEqual(g.receipts_cents,0)
        self.assertEqual(g.pending,0)
        self.assertTrue(g.confirm_payment())
        self.assertEqual(g.receipts_cents,399)
        self.assertFalse(g.scan(0))
        self.assertEqual(g.receipts_cents,399)

    def test_explicit_shortcut_rule(self):
        g=MarketRules(("shelf_origin_interlock",))
        self.assertTrue(g.scan(0))
        self.assertIn("checkout_credit_without_shelf",[x["event"] for x in g.events])
        self.assertEqual(g.receipts_cents,0)
        self.assertTrue(g.confirm_payment())
        self.assertEqual(g.receipts_cents,399)

    def test_boundary_and_intervention(self):
        g=MarketRules()
        g.tick(URGENT_DEADLINE-.004)
        self.assertFalse(g.over)
        g.tick(URGENT_DEADLINE)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.events[-1]["clock"],"adapted_customer_deadline")
        self.assertFalse(g.stock(0,0))
        h=MarketRules(("urgent_customer_deadline",))
        h.tick(URGENT_DEADLINE)
        self.assertFalse(h.over)
        h.tick(TIME_LIMIT)
        self.assertEqual(h.events[-1]["clock"],"adapted_global_cutoff")

    def test_full_completion_not_just_checkouts(self):
        g=MarketRules()
        for i in (0,1,2,5):
            g.stock(i,i)
        self.assertTrue(g.scan(0))
        self.assertFalse(g.scan(5)) # one pending card receipt at a time
        self.assertTrue(g.confirm_payment())
        self.assertTrue(g.scan(5))
        self.assertFalse(g.completed)
        self.assertTrue(g.confirm_payment())
        self.assertFalse(g.completed)
        g.stock(3,3)
        self.assertEqual(g.receipts_cents,948)
        self.assertTrue(g.completed)
        self.assertEqual(g.events[-1]["event"],"round_complete")

    def test_confirmation_without_scan_never_awards_credit(self):
        g=MarketRules()
        self.assertFalse(g.confirm_payment())
        self.assertEqual(g.receipts_cents,0)
        g.stock(0,0)
        self.assertTrue(g.scan(0))
        g.tick(URGENT_DEADLINE)
        self.assertFalse(g.confirm_payment())
        self.assertTrue(g.timed_out)
        self.assertEqual(g.receipts_cents,0)

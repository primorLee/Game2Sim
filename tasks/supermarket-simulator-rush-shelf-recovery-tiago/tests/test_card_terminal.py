import importlib.util
import unittest

@unittest.skipUnless(importlib.util.find_spec("mujoco"),"the upstream static job has no simulator")
class NativeCardTerminal(unittest.TestCase):
    def test_press_without_scanned_ticket_never_credits(self):
        from env.market import Market
        from policies.plans import confirm_checkout
        m=Market(0)
        try:
            confirm_checkout(m)
            self.assertEqual(m.rule.receipts_cents,0)
            self.assertNotIn("checkout_paid",[e["event"] for e in m.rule.events])
            presses=[e for e in m.rule.events if e["event"]=="card_terminal_pressed"]
            self.assertTrue(presses)
            self.assertGreaterEqual(presses[0]["travel_m"],.0085)
            self.assertGreaterEqual(presses[0]["normal_contact_n"],.35)
            self.assertGreaterEqual(presses[0]["dwell_s"],.064)
        finally:
            m.close()

    def test_action_name_alone_cannot_create_payment(self):
        from env.market import Market
        m=Market(0)
        try:
            # Synthetic rule-only fixture intentionally supplies a pending
            # transaction, isolating the native no-contact negative test.
            # Full physical arrival/stock/scan/payment are tested separately
            # in actual native whole-day and floor-drop control trials.
            self.assertTrue(m.rule.toggle_open())
            m.rule.customer_ready.add(0)
            m.rule.stock(0,0); self.assertTrue(m.rule.scan(0))
            # The robot is initially far from the physical register. Even a
            # named press cannot move the passive key or create payout here.
            m.arm_to(.05,.95,"press")
            self.assertEqual(m.rule.pending,0)
            self.assertEqual(m.rule.receipts_cents,0)
            self.assertNotIn("card_terminal_pressed",[e["event"] for e in m.rule.events])
        finally:
            m.close()

import unittest
from env.rules import Game


class Rules(unittest.TestCase):
    def setUp(self):
        self.g = Game([120, 145, 112, 114, 141, 153])

    def pay(self, n):
        for k in [*str(n), "OK"]:
            self.g.happen("press", key=k)

    def pack(self, scan=True):
        for i in sorted(self.g.basket):
            if scan:
                self.g.happen("scan", item=i)
            self.g.happen("pack", item=i)

    def test_receipt_resets(self):
        self.pack()
        self.pay(377)
        self.assertEqual((self.g.order, self.g.revenue, self.g.subtotal), (1, 377, 0))
        self.pack()
        self.pay(785)
        self.assertFalse(self.g.completed)
        self.assertEqual(self.g.events[-1]["event"], "amount_rejected")
        self.pay(408)
        self.assertTrue(self.g.completed)
        self.assertEqual(self.g.revenue, 785)
        self.assertEqual((self.g.score, self.g.progress), (10, 100))
        self.g.tick(200)
        self.assertFalse(self.g.timed_out)

    def test_one_cent_and_clear(self):
        self.pack()
        for amount in (376, 378, ""):
            self.pay(amount)
            self.assertEqual(self.g.revenue, 0)
        self.g.happen("press", key="4")
        self.g.happen("press", key="C")
        self.pay(377)
        self.assertEqual(self.g.revenue, 377)

    def test_amount_ablation_does_not_change_value(self):
        self.g = Game(self.g.prices, ["exact_amount"])
        self.pack()
        self.pay(378)
        self.assertEqual(self.g.revenue, 377)

    def test_unique_items_and_active_basket(self):
        for i in (3, 0, 0, 0):
            self.g.happen("scan", item=i)
        self.assertEqual(self.g.subtotal, 120)
        self.pack(False)
        self.pay(377)
        self.assertEqual(self.g.events[-1]["event"], "missing_scan")
        self.g = Game(self.g.prices, ["scan_each"])
        self.pack(False)
        self.pay(377)
        self.assertEqual(self.g.revenue, 377)

    def test_remove_item_before_payment(self):
        self.pack()
        self.g.happen("unpack", item=2)
        self.pay(377)
        self.assertEqual(self.g.events[-1]["event"], "missing_goods")
        self.g.happen("stop")
        self.assertFalse(self.g.timed_out)
        self.assertTrue(self.g.over)

    def test_idle(self):
        self.g.tick(119)
        self.assertFalse(self.g.over)
        self.g.tick(1)
        self.assertTrue(self.g.timed_out)
        self.assertEqual(self.g.revenue, 0)
        self.assertEqual(self.g.events[-1]["event"], "benchmark_timeout")

    def test_unknown_switch(self):
        with self.assertRaises(ValueError):
            Game(self.g.prices, ["free"])

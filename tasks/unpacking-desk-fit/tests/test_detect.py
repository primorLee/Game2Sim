import unittest

from env.layout import NAMES, layout
from env.rules import DWELL, Game


class Placement(unittest.TestCase):
    def ready(self, off=()):
        g = Game(layout(2), off)
        g.cover(0.17, 0.2)
        for name in NAMES:
            g.lift(name)
        return g

    def test_stable_release_then_revocation(self):
        g = self.ready()
        for _ in range(DWELL - 1):
            g.evaluate({"memo": (True, 0, True)})
        self.assertFalse(g.valid)
        g.evaluate({"memo": (True, 0, True)})
        self.assertEqual(g.valid, {"memo"})
        g.evaluate({"memo": (True, 0, False)})
        self.assertFalse(g.valid)
        self.assertEqual(g.events[-1]["event"], "revoked")

    def test_competing_items_do_not_share_credit(self):
        g = self.ready()
        for _ in range(DWELL):
            g.evaluate({"memo": (True, 0, True), "folio": (True, 0, True)})
        self.assertFalse(g.valid)

    def test_fit_and_release_are_independent(self):
        for off in [(), ("fit",), ("release",)]:
            g = self.ready(off)
            for _ in range(DWELL):
                g.evaluate(
                    {
                        "memo": (True, None, True),
                        "journal": (True, 1, False),
                        "folio": (False, None, True),
                    }
                )
            self.assertEqual("memo" in g.valid, "fit" in off)
            self.assertEqual("journal" in g.valid, "release" in off)
            self.assertNotIn("folio", g.valid)
            self.assertEqual(any(e["event"] == "credit_while_held" for e in g.events), "release" in off)

import unittest
from types import SimpleNamespace
from tests._market_import import pure_market

Market = pure_market().Market

class TerminalDriveContract(unittest.TestCase):
    def test_terminal_state_ignores_stale_drive(self):
        m=object.__new__(Market)
        m.rule=SimpleNamespace(over=True)
        # A completed/expired round cannot issue a native actuation command,
        # including one calculated from a now-stale reference alignment.
        self.assertIsNone(m.drive(-1.75,-1.48,0.0))

    def test_active_state_still_rejects_outside_aisle(self):
        m=object.__new__(Market)
        m.rule=SimpleNamespace(over=False)
        with self.assertRaisesRegex(ValueError,'outside the shop aisle'):
            m.drive(-1.75,-1.48,0.0)

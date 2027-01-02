import unittest
from env.detect import SettledContacts

class Contacts(unittest.TestCase):
    def test_held_any_speed_never_docks(self):
        d=SettledContacts(2)
        for _ in range(5):
            self.assertEqual(list(d.see([(11,"ore",.001,True,True)])),[])

    def test_airborne_fast_or_unloaded_never_docks(self):
        d=SettledContacts(2)
        for seen in ([(11,"ore",.1,False,True)],[(11,"ore",.001,False,False)],[]):
            for _ in range(5):
                self.assertEqual(list(d.see(seen)),[])

    def test_debounce_and_rearm_on_exit(self):
        d=SettledContacts(2)
        s=[(11,"ore",.02,False,True)]
        self.assertEqual(list(d.see(s)),[])
        self.assertEqual(list(d.see(s)),[(11,"ore")])
        self.assertEqual(list(d.see(s)),[])
        self.assertEqual(list(d.see([])),[])
        self.assertEqual(list(d.see(s)),[])
        self.assertEqual(list(d.see(s)),[(11,"ore")])

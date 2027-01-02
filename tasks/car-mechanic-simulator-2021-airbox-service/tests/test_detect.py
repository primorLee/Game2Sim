import unittest
from env.detect import Stable
class Detector(unittest.TestCase):
 def test_contact_debounce(self):
  d=Stable()
  for _ in range(3):self.assertEqual(list(d.update(["left"])),[])
  self.assertEqual(list(d.update(["left"])),["left"]);self.assertEqual(list(d.update(["left"])),[])
  list(d.update([]))
  for _ in range(3):self.assertEqual(list(d.update(["left"])),[])
  self.assertEqual(list(d.update(["left"])),["left"])

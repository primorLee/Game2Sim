import unittest
from env.detect import Dwell,Stroke
class Detectors(unittest.TestCase):
 def test_transient(self):
  a=Dwell(3);self.assertEqual(a.update({3}),set());a.update(set());a.update({3});a.update({3});self.assertEqual(a.update({3}),{3});self.assertEqual(a.update({3}),set())
 def test_single_contact_not_paint(self):
  s=Stroke()
  for _ in range(100):self.assertFalse(s.touch("p","sage",0,0))
  self.assertFalse(s.touch("p","sage",-.035,0));self.assertTrue(s.touch("p","sage",.035,0))
 def test_color_replacement(self):
  s=Stroke()
  for x in (-.035,0,.035):s.touch("p","sage",x,0)
  self.assertFalse(s.touch("p","ochre",0,0));self.assertFalse(s.touch("p","ochre",-.035,0));self.assertTrue(s.touch("p","ochre",.035,0))

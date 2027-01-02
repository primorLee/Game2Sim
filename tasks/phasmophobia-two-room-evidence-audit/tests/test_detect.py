from env.detect import supported_slot,survey_zone
import unittest
class DetectorTests(unittest.TestCase):
 def test_survey_grip_and_location(self):
  self.assertEqual(survey_zone((-1.4,.12,.97),True),"A")
  self.assertIsNone(survey_zone((-1.4,.12,.97),False))
  self.assertIsNone(survey_zone((0,.12,.97),True))
 def test_support(self):
  p=(-1.4,.12,.877);pairs={("instrument_0","table_top_A_0")}
  self.assertEqual(supported_slot(0,p,pairs,.01,False),"A")
  self.assertIsNone(supported_slot(0,p,set(),.01,False))
  self.assertIsNone(supported_slot(0,p,pairs,.01,True))

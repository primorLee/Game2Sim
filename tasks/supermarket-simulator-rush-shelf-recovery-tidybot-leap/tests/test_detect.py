import unittest
from env.detect import shelf_contact,in_scan_zone
from env.scene import SCAN


class Detect(unittest.TestCase):
    def test_shelf_requires_support(self):
        slots={0:(1.4,.58)}
        p=(1.4,.58,.785)
        self.assertEqual(shelf_contact(0,p,slots,{("carton_0","shelf_top_0")},.03,False),0)
        for pose,pairs,speed,held in [
            (p,set(),0,False),
            ((1.4,.78,.785),{("carton_0","shelf_top_0")},0,False),
            (p,{("carton_0","shelf_top_0")},.13,False),
            (p,{("carton_0","shelf_top_0")},0,True),
        ]:
            self.assertIsNone(shelf_contact(0,pose,slots,pairs,speed,held))

    def test_reader_requires_opposing_finger_contact_and_position(self):
        self.assertTrue(in_scan_zone(SCAN,True))
        self.assertFalse(in_scan_zone(SCAN,False))
        self.assertFalse(in_scan_zone((SCAN[0],SCAN[1]+.10,SCAN[2]),True))

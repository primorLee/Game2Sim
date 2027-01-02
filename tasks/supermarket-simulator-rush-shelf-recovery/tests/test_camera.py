import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("numpy") and importlib.util.find_spec("PIL"),
                     "this test requires the task image dependencies")
class CameraPixelContract(unittest.TestCase):
    def test_head_pixel_rotation_retains_full_optical_frame(self):
        from env.market import Market
        import numpy as np

        raw=np.zeros((480,640,3),dtype=np.uint8)
        raw[0,639]=[10,20,30]
        raw[479,0]=[80,90,100]
        m=object.__new__(Market)
        m.np=np

        def fake(camera,width,height):
            self.assertEqual((width,height),(640,480))
            return raw

        m.image=fake
        head=Market.camera_rgb(m,"head")
        self.assertEqual(head.shape,(640,480,3))
        np.testing.assert_array_equal(head[0,0],[10,20,30])
        np.testing.assert_array_equal(head[-1,-1],[80,90,100])
        self.assertIs(Market.camera_rgb(m,"wrist"),raw)
        self.assertIs(Market.camera_rgb(m,"nav"),raw)
        with self.assertRaises(ValueError):
            Market.camera_rgb(m,"overview")

    def test_letterbox_keeps_top_bottom_and_both_side_rays(self):
        import numpy as np
        from render_review import letterbox

        raw=np.empty((480,640,3),dtype=np.uint8)
        raw[:240,:320]=[21,32,43]
        raw[240:,:320]=[65,92,128]
        raw[:240,320:]=[201,142,25]
        raw[240:,320:]=[99,21,179]
        panel=letterbox(raw)
        self.assertEqual(panel.shape,(180,320,3))
        self.assertTrue(np.all(panel[:,:40]==[17,30,31]))
        self.assertTrue(np.all(panel[:,-40:]==[17,30,31]))
        for py,px,ry,rx in ((0,40,0,0),(0,279,0,639),(179,40,479,0),(179,279,479,639)):
            np.testing.assert_array_equal(panel[py,px],raw[ry,rx])
        with self.assertRaises(ValueError):
            letterbox(np.zeros((720,1280,3),dtype=np.uint8))

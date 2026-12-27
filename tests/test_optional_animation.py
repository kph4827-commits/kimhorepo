import unittest,importlib.util
from PIL import Image
from video_engine.expressions import face
from video_engine.blender_bridge import render_blend

class OptionalAnimationTests(unittest.TestCase):
    def test_face(self):
        a=Image.new("RGBA",(64,64))
        self.assertNotEqual(face(a,(32,32),20).tobytes(),a.tobytes())
    @unittest.skipUnless(importlib.util.find_spec("cv2"),"Optional OpenCV missing")
    def test_flow(self):
        from video_engine.interpolation import interpolate_flow
        a=Image.new("RGB",(32,32),"red")
        b=Image.new("RGB",(32,32),"blue")
        self.assertEqual(interpolate_flow(a,b,0).tobytes(),a.tobytes())
        self.assertEqual(interpolate_flow(a,b,1).tobytes(),b.tobytes())
        self.assertEqual(interpolate_flow(a,b,.5).size,a.size)

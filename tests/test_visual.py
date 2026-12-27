import unittest
from PIL import Image
from video_engine.camera import camera_view
from video_engine.effects import crossfade,vignette,glow
from video_engine.composite import grade,supersampled

class VisualTests(unittest.TestCase):
    def test_effects(self):
        a=Image.new("RGBA",(16,16),(0,0,0,255))
        b=Image.new("RGBA",(16,16),(255,255,255,255))
        self.assertEqual(crossfade(a,b,0).tobytes(),a.tobytes())
        self.assertEqual(crossfade(a,b,1).tobytes(),b.tobytes())
        for result in (vignette(b),glow(b),grade(b)):
            self.assertEqual(result.size,b.size)
            self.assertEqual(result.getpixel((0,0))[3],255)
    def test_camera(self):
        self.assertEqual(camera_view(Image.new("RGB",(32,16)),16,16,1.2).size,(16,16))
    def test_supersampling(self):
        self.assertEqual(supersampled(lambda w,h:Image.new("RGBA",(w,h)),8,8).size,(8,8))

import unittest
from PIL import Image
from video_engine.easing import ease
from video_engine.transform import sprite

class AnimationTests(unittest.TestCase):
    def test_easing(self):
        for mode in ("linear","smooth","in_quad","out_quad","in_out_sine","smoother"):
            self.assertAlmostEqual(ease(0,mode),0)
            self.assertAlmostEqual(ease(1,mode),1)
    def test_sprite(self):
        a=Image.new("RGBA",(32,32))
        b=Image.new("RGBA",(8,8),"red")
        self.assertEqual(sprite(a,b,16,16).getpixel((16,16)),(255,0,0,255))
        self.assertEqual(a.getpixel((16,16)),(0,0,0,0))

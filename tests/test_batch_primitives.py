import unittest
from PIL import Image
from video_engine.color import color_adjust
from video_engine.filters import sharpen,grayscale,denoise
from video_engine.geometry import bezier,bounds_overlap
from video_engine.timeline import Clip,active_clips,duration,frame_count

class BatchTests(unittest.TestCase):
    def test_color(self):
        im=Image.new("RGBA",(8,8),(100,80,60,123))
        self.assertEqual(color_adjust(im).tobytes(),im.tobytes())
        for fn in (sharpen,grayscale,denoise):
            self.assertEqual(fn(im).getpixel((0,0))[3],123)
    def test_geometry(self):
        self.assertEqual(bezier((0,0),(1,1),(2,2),(3,3),1),(3,3))
        self.assertTrue(bounds_overlap((0,0,2,2),(1,1,3,3)))
    def test_timeline(self):
        a=Clip(0,2,None,2)
        b=Clip(1,2,None,1)
        self.assertEqual(active_clips([a,b],1),[b,a])
        self.assertEqual(duration([a,b]),3)
        self.assertEqual(frame_count(1,30),30)

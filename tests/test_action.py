import unittest
from PIL import Image
from video_engine.action import impact,shake_offset
from video_engine.trails import motion_trail

class ActionTests(unittest.TestCase):
    def test_impact(self):
        a=Image.new("RGBA",(32,32),"black")
        self.assertEqual(impact(a,16,16,1).tobytes(),a.tobytes())
        self.assertEqual(impact(a,16,16,.2).size,a.size)
    def test_shake(self):
        self.assertEqual(shake_offset(0),(0,0))
    def test_trail(self):
        a=Image.new("RGBA",(8,8),"red")
        self.assertEqual(motion_trail([a]).tobytes(),a.tobytes())

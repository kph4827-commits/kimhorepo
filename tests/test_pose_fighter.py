import unittest
from PIL import Image
from video_engine.pose_fighter import pose_fighter
from video_engine.footwork import footwork

class PoseFighterTests(unittest.TestCase):
    def test_motion(self):
        a=Image.new("RGBA",(320,180))
        self.assertNotEqual(pose_fighter(a,160,150,0).tobytes(),pose_fighter(a,160,150,.3).tobytes())
    def test_cycle(self):
        self.assertEqual(footwork(0),footwork(1.2))

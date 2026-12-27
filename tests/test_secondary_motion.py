import unittest
from PIL import Image
from video_engine.secondary_motion import follow_chain
from video_engine.motion_blur import motion_blur

class SecondaryMotionTests(unittest.TestCase):
    def test_follow(self):
        p=follow_chain([(0,0,0,0)],(10,0),.05)
        self.assertGreater(p[0][0],0)
    def test_blur(self):
        a=Image.new("RGBA",(8,8),(100,50,20,128))
        self.assertEqual(motion_blur(lambda t:a,1).tobytes(),a.tobytes())

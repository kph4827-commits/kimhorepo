import unittest
from video_engine.layered_action import render_layered

class LayeredActionTests(unittest.TestCase):
    def test_motion(self):
        a=render_layered(0,160,90)
        b=render_layered(.65,160,90)
        self.assertEqual(a.size,(160,90))
        self.assertEqual(a.mode,"RGBA")
        self.assertNotEqual(a.tobytes(),b.tobytes())

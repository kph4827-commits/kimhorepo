import unittest
from PIL import Image
from video_engine.quality_gate import inspect_frames
from video_engine.render_profile import profile

class QualityGateTests(unittest.TestCase):
    def test_motion(self):
        a=Image.new("RGB",(8,8),"black")
        b=Image.new("RGB",(8,8),"white")
        self.assertEqual(inspect_frames([a,a,b])["static_fraction"],.5)
    def test_profile(self):
        self.assertEqual(profile("quality").width,1920)
        with self.assertRaises(ValueError):profile("unknown")

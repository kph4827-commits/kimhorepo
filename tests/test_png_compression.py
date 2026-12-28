import unittest
from video_engine.blender_smoke import render_blender_motion_smoke
class PngCompressionTests(unittest.TestCase):
    def test_limits(self):
        for value in (-1,101,True):
            with self.subTest(value=value),self.assertRaises(ValueError):render_blender_motion_smoke(png_compression=value)

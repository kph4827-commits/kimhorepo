import unittest
from video_engine.blender_smoke import render_blender_motion_smoke
class RenderPresetTests(unittest.TestCase):
    def test_invalid_camera(self):
        with self.assertRaises(ValueError):render_blender_motion_smoke(camera="unknown")
    def test_tracking_requires_motion(self):
        with self.assertRaises(ValueError):render_blender_motion_smoke(camera="tracking")
    def test_invalid_light(self):
        with self.assertRaises(ValueError):render_blender_motion_smoke(lighting="unknown")

import unittest
from video_engine.blender_smoke import render_blender_motion_smoke
class RenderHoldOptions(unittest.TestCase):
    def test_no_implicit_hold(self):
        with self.assertRaises(ValueError):render_blender_motion_smoke(reuse_static_frames=True)
    def test_invalid_flag(self):
        with self.assertRaises(ValueError):render_blender_motion_smoke(reuse_static_frames=1)

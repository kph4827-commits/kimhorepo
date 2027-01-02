import unittest
from video_engine.blender_smoke import render_blender_motion_smoke
class RenderLinkPolicy(unittest.TestCase):
    def test_invalid_reuse_remains_rejected(self):
        with self.assertRaises(ValueError):render_blender_motion_smoke(reuse_static_frames=True)

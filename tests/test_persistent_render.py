import unittest
from video_engine.blender_smoke import render_blender_motion_smoke
class PersistentRenderTests(unittest.TestCase):
    def test_invalid_flag(self):
        with self.assertRaises(ValueError):render_blender_motion_smoke(persistent_data=1)

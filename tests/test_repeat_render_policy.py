import unittest
from video_engine.blender_smoke import render_blender_motion_smoke
class RepeatRenderPolicy(unittest.TestCase):
    def test_requires_explicit_static_reuse(self):
        with self.assertRaisesRegex(ValueError,"Repeated reuse"):render_blender_motion_smoke(reuse_repeated_frames=True)
        with self.assertRaisesRegex(ValueError,"Repeated reuse"):render_blender_motion_smoke(reuse_repeated_frames=1)

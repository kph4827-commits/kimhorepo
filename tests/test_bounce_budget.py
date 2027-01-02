import unittest,shutil
from video_engine.blender_smoke import render_blender_motion_smoke
class BounceBudget(unittest.TestCase):
    def test_invalid(self):
        for value in (0,True,13):
            with self.assertRaisesRegex(ValueError,"bounce"):render_blender_motion_smoke(max_bounces=value)
    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_render(self):
        r=render_blender_motion_smoke(frames=2,resolution=(64,64),samples=2,max_bounces=2)
        self.assertEqual((r["status"],r["max_bounces"],r["rendered_frames"]),("pass",2,2))

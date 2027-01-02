import unittest,shutil
from video_engine.blender_smoke import render_blender_motion_smoke
class AdaptiveSampling(unittest.TestCase):
    def test_invalid(self):
        for value in (0,True,float("nan"),1.1):
            with self.assertRaisesRegex(ValueError,"noise threshold"):render_blender_motion_smoke(noise_threshold=value)
    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_real_render(self):
        r=render_blender_motion_smoke(frames=2,resolution=(64,64),samples=4,noise_threshold=.2)
        self.assertEqual((r["status"],r["noise_threshold"],r["rendered_frames"]),("pass",.2,2))

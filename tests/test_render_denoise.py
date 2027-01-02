import unittest,shutil
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke
class DenoiseRender(unittest.TestCase):
    def test_invalid_option(self):
        with self.assertRaisesRegex(ValueError,"denoise"):render_blender_motion_smoke(denoise=1)
    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_actual_denoise(self):
        r=render_blender_motion_smoke(frames=2,resolution=(64,64),samples=2,lighting="studio",denoise=True)
        self.assertEqual(r["status"],"pass");self.assertTrue(r["denoise"]);self.assertEqual(r["denoise_method"],"cpu_median_3x3");self.assertEqual(r["denoised_unique_frames"],2);self.assertEqual(r["rendered_frames"],2)

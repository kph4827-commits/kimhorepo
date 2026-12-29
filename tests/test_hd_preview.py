import unittest
from unittest.mock import patch
from video_engine.blender_smoke import plan_preview_resources,render_blender_motion_smoke
class HDPreviewTests(unittest.TestCase):
    def test_hd_and_portrait_exact_budgets(self):
        for resolution in ((1920,1080),(1080,1920)):
            r=plan_preview_resources(frames=2,resolution=resolution,samples=1,max_raw_rgb_bytes=12441600,max_pixel_samples=4147200)
            self.assertEqual(r["pixel_samples"],4147200)
            self.assertEqual(r["raw_rgb_total_bytes"],12441600)
    def test_extended_resolution_requires_both_budgets(self):
        with patch("shutil.which",side_effect=AssertionError("renderer started")):
            for opts in ({},{"max_raw_rgb_bytes":20000000},{"max_pixel_samples":10000000}):
                with self.assertRaisesRegex(ValueError,"High-resolution preview requires"):
                    render_blender_motion_smoke(frames=2,resolution=(1920,1080),**opts)
            with self.assertRaisesRegex(ValueError,"Raw RGB workload"):
                render_blender_motion_smoke(frames=2,resolution=(1920,1080),samples=1,max_raw_rgb_bytes=12441599,max_pixel_samples=4147200)
            with self.assertRaisesRegex(ValueError,"Pixel sample budget"):
                render_blender_motion_smoke(frames=2,resolution=(1920,1080),samples=1,max_raw_rgb_bytes=12441600,max_pixel_samples=4147199)
    def test_hard_resolution_limit(self):
        for dims in ((1920,1082),(1922,1080),(1919,1080)):
            with self.assertRaisesRegex(ValueError,"Resolution"):
                plan_preview_resources(resolution=dims,max_raw_rgb_bytes=10**9,max_pixel_samples=10**9)

import unittest
from unittest.mock import patch
from video_engine.blender_smoke import plan_preview_resources,render_blender_motion_smoke
class PreviewResources(unittest.TestCase):
    def test_budget(self):
        r=plan_preview_resources(frames=4,resolution=(64,64),png_cache_frames=8,max_png_cache_bytes=64*64*3*2)
        self.assertEqual(r,dict(raw_rgb_frame_bytes=12288,raw_rgb_total_bytes=49152,png_cache_frames=2,png_cache_capacity_bytes=24576,pixel_samples=32768))
        with patch("shutil.which",side_effect=AssertionError("render started")):
            with self.assertRaisesRegex(ValueError,"Raw RGB workload"):render_blender_motion_smoke(frames=4,resolution=(64,64),max_raw_rgb_bytes=49151)

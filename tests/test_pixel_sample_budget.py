import unittest
from unittest.mock import patch
from video_engine.blender_smoke import plan_preview_resources,render_blender_motion_smoke
class PixelSampleBudget(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(plan_preview_resources(frames=4,resolution=(64,64),samples=1,max_pixel_samples=16384)["pixel_samples"],16384)
        with patch("shutil.which",side_effect=AssertionError("render started")):
            with self.assertRaisesRegex(ValueError,"Pixel sample budget exceeded"):
                render_blender_motion_smoke(frames=4,resolution=(64,64),samples=1,max_pixel_samples=16383)

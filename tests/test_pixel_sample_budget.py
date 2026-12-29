import unittest
from unittest.mock import patch
from video_engine.blender_smoke import plan_preview_resources,render_blender_motion_smoke
class PixelSampleBudget(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(plan_preview_resources(frames=4,resolution=(64,64),samples=1,max_pixel_samples=16384)["pixel_samples"],16384)
        with patch("shutil.which",side_effect=AssertionError("render started")):
            with self.assertRaisesRegex(ValueError,"Pixel sample budget exceeded"):
                render_blender_motion_smoke(frames=4,resolution=(64,64),samples=1,max_pixel_samples=16383)

    def test_reject_before_orbit_or_geometry(self):
        with patch("video_engine.blender_smoke.plan_orbit_camera",side_effect=AssertionError("orbit calculated")),patch("video_engine.blender_smoke.plan_render_geometry",side_effect=AssertionError("geometry calculated")):
            with self.assertRaisesRegex(ValueError,"Pixel sample budget exceeded"):
                render_blender_motion_smoke(frames=4,camera="orbit",resolution=(64,64),samples=1,max_pixel_samples=16383)

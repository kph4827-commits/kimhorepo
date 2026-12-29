import unittest
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke
class OrbitEasing(unittest.TestCase):
    def test_validation(self):
        with patch("shutil.which",side_effect=AssertionError("render started")):
            for kw in (dict(camera="orbit",orbit_easing="bad"),dict(camera="wide",orbit_easing="smooth")):
                with self.assertRaisesRegex(ValueError,"orbit easing"):render_blender_motion_smoke(**kw)
    def test_smooth_preflight(self):
        with patch("shutil.which",return_value=None):
            self.assertEqual(render_blender_motion_smoke(camera="orbit",orbit_easing="smooth",orbit_total_frames=8,orbit_frame_offset=2)["status"],"unavailable")

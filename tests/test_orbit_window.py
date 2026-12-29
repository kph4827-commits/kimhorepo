import unittest
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke
class OrbitWindow(unittest.TestCase):
    def test_window_validation_without_blender(self):
        with patch("shutil.which",side_effect=AssertionError("unneeded render")):
            for kw in (dict(orbit_frame_offset=1),dict(orbit_total_frames=3),dict(orbit_frame_offset=True),dict(orbit_total_frames=100001)):
                with self.assertRaisesRegex(ValueError,"orbit frame window"):render_blender_motion_smoke(camera="orbit",**kw)
            with self.assertRaisesRegex(ValueError,"requires orbit"):render_blender_motion_smoke(orbit_total_frames=8)
    def test_valid_window_preflight(self):
        with patch("shutil.which",return_value=None):
            r=render_blender_motion_smoke(camera="orbit",frames=4,orbit_frame_offset=2,orbit_total_frames=8)
            self.assertEqual(r["status"],"unavailable")

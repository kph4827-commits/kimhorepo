import unittest
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke
class OrbitStepBudget(unittest.TestCase):
    def test_full_shot_budget_before_render(self):
        with patch("shutil.which",side_effect=AssertionError("render started")):
            with self.assertRaisesRegex(ValueError,"step budget exceeded"):render_blender_motion_smoke(camera="orbit",frames=2,orbit_total_frames=4,orbit_degrees=-90,orbit_easing="smooth",max_orbit_step_degrees=20)
            with self.assertRaisesRegex(ValueError,"Invalid orbit step budget"):render_blender_motion_smoke(max_orbit_step_degrees=20)
        with patch("shutil.which",return_value=None):
            r=render_blender_motion_smoke(camera="orbit",frames=4,orbit_frame_offset=4,orbit_total_frames=8,orbit_degrees=-90,orbit_easing="smooth",max_orbit_step_degrees=20)
            self.assertEqual(r["status"],"unavailable")

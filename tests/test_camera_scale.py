import unittest
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke
class CameraScaleTests(unittest.TestCase):
    def test_invalid_and_valid_without_blender(self):
        for v in (True,.74,1.51,float("nan")):
            with self.assertRaisesRegex(ValueError,"camera scale"):
                render_blender_motion_smoke(camera_scale=v)
        with patch("video_engine.blender_smoke.shutil.which",return_value=None):
            for v in (.75,1.,1.5):
                self.assertEqual(render_blender_motion_smoke(camera_scale=v)["status"],"unavailable")

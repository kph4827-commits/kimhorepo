import unittest
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke
class ExposureTests(unittest.TestCase):
    def test_validate(self):
        for v in (True,-2.01,2.01,float("nan")):
            with self.assertRaisesRegex(ValueError,"exposure EV"):render_blender_motion_smoke(exposure_ev=v)
        with patch("video_engine.blender_smoke.shutil.which",return_value=None):
            self.assertEqual(render_blender_motion_smoke(exposure_ev=.3)["status"],"unavailable")

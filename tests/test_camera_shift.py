import unittest
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke
class CameraShiftTests(unittest.TestCase):
    def test_bounded_shift(self):
        for v in ((.16,0),(0,float("nan")),(True,0),(0,),None):
            with self.assertRaisesRegex(ValueError,"camera shift"):render_blender_motion_smoke(camera_shift=v)
        with patch("video_engine.blender_smoke.shutil.which",return_value=None):
            self.assertEqual(render_blender_motion_smoke(camera_shift=(.05,-.05))["status"],"unavailable")

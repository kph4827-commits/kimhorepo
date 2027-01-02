import unittest
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke
class LightSizeTests(unittest.TestCase):
    def test_validate(self):
        for v in (True,.49,2.01,float("inf")):
            with self.assertRaisesRegex(ValueError,"light size scale"):render_blender_motion_smoke(light_size_scale=v)
        with patch("video_engine.blender_smoke.shutil.which",return_value=None):
            self.assertEqual(render_blender_motion_smoke(light_size_scale=1.2)["status"],"unavailable")

import unittest
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke
class LightEnergyTests(unittest.TestCase):
    def test_scale_validation(self):
        for v in (True,.49,1.51,float("inf")):
            with self.assertRaisesRegex(ValueError,"light energy scale"):render_blender_motion_smoke(light_energy_scale=v)
        with patch("video_engine.blender_smoke.shutil.which",return_value=None):
            self.assertEqual(render_blender_motion_smoke(light_energy_scale=1.1)["status"],"unavailable")

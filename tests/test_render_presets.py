import unittest
from video_engine.blender_smoke import render_blender_motion_smoke
class RenderPresetTests(unittest.TestCase):
    def test_invalid_camera(self):
        with self.assertRaises(ValueError):render_blender_motion_smoke(camera="unknown")
    def test_tracking_requires_motion(self):
        with self.assertRaises(ValueError):render_blender_motion_smoke(camera="tracking")
    def test_invalid_light(self):
        with self.assertRaises(ValueError):render_blender_motion_smoke(lighting="unknown")

    def test_surface_style_validation(self):
        from unittest.mock import patch
        with patch("shutil.which",side_effect=AssertionError("renderer looked up")):
            with self.assertRaisesRegex(ValueError,"Invalid surface style"):render_blender_motion_smoke(surface_style="unknown")
        with patch("shutil.which",return_value=None):
            for style in ("default","metallic","matte_ceramic"):
                self.assertEqual(render_blender_motion_smoke(surface_style=style)["status"],"unavailable")

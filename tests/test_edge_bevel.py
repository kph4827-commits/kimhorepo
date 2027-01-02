import unittest
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke
class EdgeBevelTests(unittest.TestCase):
    def test_invalid_bevel_rejected_before_renderer(self):
        with patch("shutil.which",side_effect=AssertionError("looked up renderer")):
            for v in (True,-.01,.10001,float("nan"),"0.05"):
                with self.subTest(v=v),self.assertRaisesRegex(ValueError,"Invalid edge bevel"):
                    render_blender_motion_smoke(edge_bevel=v)
    def test_valid_range(self):
        with patch("shutil.which",return_value=None):
            for v in (0,.05,.1):
                self.assertEqual(render_blender_motion_smoke(edge_bevel=v)["status"],"unavailable")

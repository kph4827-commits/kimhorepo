import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import inspect_clip_seams,rgb_difference
class SeamROI(unittest.TestCase):
    def test_region_and_buffer(self):
        a=Image.new("RGB",(8,8));b=a.copy();b.paste("white",(4,0,8,8))
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),8,8,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *args:(f for f in (a,b,a))),patch("video_engine.decoded_quality.rgb_difference",wraps=rgb_difference) as diff:
            r=inspect_clip_seams("x",[1,2],region_px=(0,0,4,8))
            self.assertTrue(r["passed"]);self.assertEqual([s["change"] for s in r["seams"]],[0,0]);self.assertIsNotNone(diff.call_args_list[1].kwargs["out"])
            self.assertFalse(inspect_clip_seams("x",[1,2])["passed"])
            with self.assertRaises(ValueError):inspect_clip_seams("x",[1],region_px=(0,0,9,8))

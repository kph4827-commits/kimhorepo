import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_timed_mp4
class TimedMeanMAE(unittest.TestCase):
    def test_mean_gate_and_rgb_no_conversion(self):
        refs=[Image.new("RGB",(4,4),(10,10,10)),Image.new("RGB",(4,4),(20,20,20))]
        actual=[Image.new("RGB",(4,4),(0,0,0)),Image.new("RGB",(4,4),(0,0,0))]
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(f for f in actual)),patch("video_engine.frame_timing._video_pts",side_effect=lambda *a:(t for t in (0.,.04))),patch.object(Image.Image,"convert",side_effect=AssertionError("unneeded copy")):
            r=compare_timed_mp4("x",zip((0.,.04),refs),max_frame_mae=20,max_mean_mae=14)
            self.assertEqual(r["mean_mae"],15)
            self.assertFalse(r["passed"]);self.assertEqual(r["pixel_bad_frames"],0)
            self.assertTrue(compare_timed_mp4("x",zip((0.,.04),refs),max_frame_mae=20,max_mean_mae=15)["passed"])

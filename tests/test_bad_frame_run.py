import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_mp4
class BadFrameRun(unittest.TestCase):
    def test_run_gate(self):
        refs=[Image.new("RGB",(4,4),(0,0,0)) for _ in range(5)]
        actual=[Image.new("RGB",(4,4),(x,x,x)) for x in (0,40,40,0,40)]
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(f for f in actual)):
            r=compare_mp4("x",refs,max_frame_mae=20,max_bad_frame_fraction=.6,max_consecutive_bad_frames=1)
            s=compare_mp4("x",refs,max_frame_mae=20,max_bad_frame_fraction=.6,max_consecutive_bad_frames=2)
        self.assertEqual((r["bad_frames"],r["longest_bad_run"]),(3,2))
        self.assertFalse(r["passed"]);self.assertTrue(s["passed"]);self.assertTrue(r["bad_frame_fraction_passed"])
        with self.assertRaises(ValueError):compare_mp4("x",refs,max_consecutive_bad_frames=1)

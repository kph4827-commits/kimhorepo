import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_mp4
class BadFrameFraction(unittest.TestCase):
    def test_allow_explicit_fraction(self):
        refs=[Image.new("RGB",(4,4),(0,0,0)) for _ in range(4)]
        actual=[Image.new("RGB",(4,4),(x,x,x)) for x in (0,40,0,0)]
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(f for f in actual)):
            strict=compare_mp4("x",refs,max_frame_mae=20)
            allowed=compare_mp4("x",refs,max_frame_mae=20,max_bad_frame_fraction=.25)
            denied=compare_mp4("x",refs,max_frame_mae=20,max_bad_frame_fraction=.24)
            mean=compare_mp4("x",refs,max_frame_mae=20,max_bad_frame_fraction=.25,max_mean_mae=9)
        self.assertFalse(strict["passed"]);self.assertTrue(allowed["passed"]);self.assertFalse(allowed["frame_mae_passed"])
        self.assertEqual((allowed["bad_frames"],allowed["bad_frame_fraction"]),(1,.25))
        self.assertFalse(denied["passed"]);self.assertFalse(mean["passed"])
        with self.assertRaises(ValueError):compare_mp4("x",refs,max_bad_frame_fraction=.1)

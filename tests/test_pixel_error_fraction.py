import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_mp4
class PixelErrorFraction(unittest.TestCase):
    def test_any_channel_and_roi_denominator(self):
        ref=Image.new("RGB",(4,4),(0,0,0));actual=ref.copy();actual.putpixel((0,0),(0,40,0));actual.putpixel((1,1),(20,0,0))
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(x for x in [actual])):
            r=compare_mp4("x",[ref],region_px=(0,0,2,2),pixel_error_threshold=20,max_error_pixel_fraction=.24)
            s=compare_mp4("x",[ref],region_px=(0,0,2,2),pixel_error_threshold=20,max_error_pixel_fraction=.25)
        self.assertEqual((r["error_pixels"],r["error_pixel_fraction"]),(1,.25))
        self.assertFalse(r["passed"]);self.assertTrue(s["passed"])
        with self.assertRaises(ValueError):compare_mp4("x",[ref],pixel_error_threshold=20)

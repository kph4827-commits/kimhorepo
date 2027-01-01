import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_mp4
class WorstPixelGate(unittest.TestCase):
    def test_worst_and_mean(self):
        refs=[Image.new("RGB",(4,4)) for _ in range(4)]
        actual=[x.copy() for x in refs];actual[1].paste((100,0,0),(0,0,4,4))
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(x for x in actual)):
            r=compare_mp4("x",refs,pixel_error_threshold=20,max_error_pixel_fraction=.25,max_worst_error_pixel_fraction=.99)
            s=compare_mp4("x",refs,pixel_error_threshold=20,max_error_pixel_fraction=.25,max_worst_error_pixel_fraction=1)
        self.assertEqual((r["error_pixel_fraction"],r["worst_error_pixel_fraction"]),(0.25,1))
        self.assertTrue(r["pixel_fraction_passed"]);self.assertFalse(r["passed"]);self.assertTrue(s["passed"])

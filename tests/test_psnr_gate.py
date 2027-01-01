import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_mp4
class PSNRGate(unittest.TestCase):
    def test_gates(self):
        refs=[Image.new("RGB",(4,4),(0,0,0))]
        actual=[Image.new("RGB",(4,4),(10,10,10))]
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(x for x in actual)):
            r=compare_mp4("x",refs,min_psnr_db=30)
            self.assertFalse(r["passed"]);self.assertTrue(compare_mp4("x",refs,min_psnr_db=28)["passed"])
            self.assertTrue(compare_mp4("x",actual,min_psnr_db=100)["passed"])
            self.assertFalse(compare_mp4("x",refs,min_psnr_db=28,max_mean_mae=9)["passed"])
        with self.assertRaises(ValueError):compare_mp4("x",refs,min_psnr_db=True)

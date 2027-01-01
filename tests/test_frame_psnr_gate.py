import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_mp4
class FramePSNRGate(unittest.TestCase):
    def test_worst_frame_gate(self):
        refs=[Image.new("RGB",(4,4),(0,0,0)) for _ in range(4)]
        actual=[Image.new("RGB",(4,4),(x,x,x)) for x in (0,20,0,0)]
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(x for x in actual)):
            r=compare_mp4("x",refs,min_psnr_db=28,min_frame_psnr_db=23)
            self.assertTrue(r["psnr_passed"]);self.assertFalse(r["passed"]);self.assertEqual(r["worst_psnr_frame"],1)
            self.assertTrue(compare_mp4("x",refs,min_frame_psnr_db=22)["passed"])
            self.assertTrue(compare_mp4("x",actual,min_frame_psnr_db=100)["passed"])

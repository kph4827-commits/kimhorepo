import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_mp4
class StructuralQualityGate(unittest.TestCase):
    def test_worst_gate_combines(self):
        refs=[Image.new("RGBA",(8,8),(0,0,0,255)) for _ in range(2)]
        actual=[Image.new("RGB",(8,8)),Image.new("RGB",(8,8),(255,255,255))]
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),8,8,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(x for x in actual)):
            r=compare_mp4("x",refs,structural=True,min_worst_block_ssim=.9,max_mean_mae=255)
            self.assertTrue(r["mean_mae_passed"]);self.assertFalse(r["structural_passed"]);self.assertFalse(r["passed"])
            self.assertTrue(compare_mp4("x",refs,structural=True,min_worst_block_ssim=0)["passed"])
        with self.assertRaises(ValueError):compare_mp4("x",refs,min_worst_block_ssim=.9)
    def test_exact_rgb_skips_structural_work(self):
        ref=Image.new("RGB",(8,8))
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),8,8,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(x for x in [ref.copy()])),patch("video_engine.decoded_quality.block_luma_ssim",side_effect=AssertionError("unnecessary structural work")):
            self.assertTrue(compare_mp4("x",[ref],structural=True,min_worst_block_ssim=1)["passed"])

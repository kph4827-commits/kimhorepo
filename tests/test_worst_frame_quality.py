import unittest
from unittest.mock import patch
from PIL import Image
from video_engine.decoded_quality import compare_mp4
from video_engine.structural_quality import source_quality_gate

class WorstFrameTests(unittest.TestCase):
    def test_outlier_detected(self):
        refs=[Image.new("RGB",(4,4),"white") for _ in range(20)]
        frames=list(refs);frames[8]=Image.new("RGB",(4,4),"black")
        with patch("video_engine.decoded_quality._metadata",return_value=("unused",4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(x for x in frames)):
            r=compare_mp4("unused",refs,structural=True)
        self.assertEqual(r["worst_mae_frame"],8);self.assertEqual(r["worst_ssim_frame"],8)
        self.assertAlmostEqual(r["mae"],12.75)
        self.assertTrue(source_quality_gate(r,max_mae=15)["passed"])
        self.assertEqual(source_quality_gate(r,max_mae=15,max_frame_mae=20,min_frame_block_ssim=.5)["reasons"],("high_worst_frame_error","low_worst_frame_similarity"))
    def test_limits(self):
        with self.assertRaises(ValueError):source_quality_gate({"block_luma_ssim":1,"mae":0},max_frame_mae=256)

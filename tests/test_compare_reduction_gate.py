import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_mp4
class ComparisonGate(unittest.TestCase):
    def test_extreme_and_gate(self):
        refs=[Image.new("RGB",(4,4),(255,0,128))]
        actual=[Image.new("RGB",(4,4),(0,255,128))]
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("test.mp4"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(x for x in actual)):
            r=compare_mp4("test.mp4",refs,max_mean_mae=169)
            s=compare_mp4("test.mp4",refs,max_mean_mae=170)
        self.assertEqual((r["mae"],r["mse"]),(170,43350))
        self.assertFalse(r["passed"]);self.assertTrue(s["passed"])
        with self.assertRaises(ValueError):compare_mp4("test.mp4",refs,max_mean_mae=True)

import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_mp4,compare_timed_mp4
class IntegerComparison(unittest.TestCase):
    def test_extreme_error_exact(self):
        refs=[Image.new("RGB",(4,4),(255,0,128)),Image.new("RGB",(4,4),(0,255,0))]
        actual=[Image.new("RGB",(4,4),(0,255,128)),Image.new("RGB",(4,4),(255,0,0))]
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("test.mp4"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(i for i in actual)),patch("video_engine.frame_timing._video_pts",side_effect=lambda *a:(i for i in (0.,.04))):
            r=compare_mp4("test.mp4",refs)
            t=compare_timed_mp4("test.mp4",zip((0.,.04),refs),max_frame_mae=170.)
        self.assertEqual((r["mae"],r["mse"]),(170.,43350.))
        self.assertEqual(t["mean_mae"],170.)
        self.assertTrue(t["passed"])

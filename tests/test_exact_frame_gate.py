import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
import numpy as np
from video_engine.decoded_quality import compare_mp4
class ExactFrameGate(unittest.TestCase):
    def test_skip_exact_work(self):
        refs=[Image.new("RGB",(8,8)) for _ in range(4)];actual=[r.copy() for r in refs];actual[1].paste("white",(0,0,8,8))
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),8,8,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(f for f in actual)),patch("video_engine.decoded_quality.np.einsum",wraps=np.einsum) as square,patch("video_engine.decoded_quality.np.greater",wraps=np.greater) as mask:
            r=compare_mp4("x",refs,min_exact_frame_fraction=.75,pixel_error_threshold=0,max_error_pixel_fraction=.25)
            self.assertTrue(r["passed"]);self.assertEqual(r["exact_frames"],3);self.assertEqual((square.call_count,mask.call_count),(1,1))
            self.assertFalse(compare_mp4("x",refs,min_exact_frame_fraction=.76)["passed"])

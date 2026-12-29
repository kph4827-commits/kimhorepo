import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_timed_mp4,block_luma_ssim
class TimedFailureBudget(unittest.TestCase):
    def test_union_and_exact_fast_path(self):
        refs=[Image.new("RGB",(8,8)) for _ in range(3)]
        actual=[r.copy() for r in refs];actual[1].paste("white",(0,0,8,8))
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),8,8,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(f for f in actual)),patch("video_engine.frame_timing._video_pts",side_effect=lambda *a:(t for t in (0,.05,.08))),patch("video_engine.decoded_quality.block_luma_ssim",wraps=block_luma_ssim) as score:
            def run(**kw):return compare_timed_mp4("x",zip((0,.04,.08),refs),min_frame_block_ssim=.9,**kw)
            r=run(max_failed_frame_fraction=.34);self.assertTrue(r["passed"]);self.assertEqual(r["failed_frames"],1);self.assertEqual(score.call_count,1)
            self.assertFalse(run(max_failed_frame_fraction=.3)["passed"])
            self.assertFalse(run(max_failed_frame_fraction=.34,max_mean_mae=1)["passed"])
            self.assertFalse(run()["passed"])

import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine.decoded_quality import inspect_clip_seams
class SeamRGBBudget(unittest.TestCase):
    def test_prefix_budget(self):
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(Image.new("RGB",(4,4),(i,i,i)) for i in range(10))) as decode:
            with self.assertRaisesRegex(ValueError,"budget exceeded"):inspect_clip_seams("x",[2],stop_after_last_boundary=True,context_pairs=1,max_decoded_rgb_bytes=191)
            decode.assert_not_called()
            r=inspect_clip_seams("x",[2],stop_after_last_boundary=True,context_pairs=1,max_decoded_rgb_bytes=192)
            self.assertEqual((r["frames_examined"],r["decoded_rgb_bytes"]),(4,192))
            with self.assertRaisesRegex(ValueError,"bounded prefix"):inspect_clip_seams("x",[2],max_decoded_rgb_bytes=192)

    def test_invalid_seam_threshold_rejected_before_metadata(self):
        with patch("video_engine.decoded_quality._metadata",side_effect=AssertionError("metadata opened")):
            for invalid in (True,"0.1",None,float("nan"),-1):
                with self.subTest(invalid=invalid):
                    with self.assertRaisesRegex(ValueError,"Invalid seam limit"):inspect_clip_seams("x",[2],max_change=invalid)

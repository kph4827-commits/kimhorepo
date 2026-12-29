import unittest
from unittest.mock import patch
from PIL import Image
from video_engine.decoded_quality import compare_encoded_mp4
from video_engine.frame_timing import timestamp_alignment_report
class EncodedTimingGate(unittest.TestCase):
    def test_same_pixels_different_times_fail_and_same_times_pass(self):
        frames=[Image.new("RGB",(8,8),(v,v,v)) for v in (40,80)]
        def alignment(path,stamps,**kw):return timestamp_alignment_report(stamps,(0.,.050 if path=="slow" else 1/24),**kw)
        with patch("video_engine.decoded_quality._metadata",side_effect=lambda p,_:(p,8,8,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *_:(f for f in frames)),patch("video_engine.decoded_quality._video_pts",side_effect=lambda *_:(x for x in (0.,1/24))),patch("video_engine.decoded_quality.inspect_timestamp_alignment",side_effect=alignment):
            r=compare_encoded_mp4("slow","ref",require_timing_match=True,max_mean_mae=0.)
            self.assertTrue(r["exact"]);self.assertFalse(r["passed"]);self.assertFalse(r["timing_passed"])
            self.assertTrue(compare_encoded_mp4("equal","ref",require_timing_match=True)["passed"])
    def test_bad_policy_rejects_before_metadata(self):
        with patch("video_engine.decoded_quality._metadata",side_effect=AssertionError("probed invalid request")):
            for kw in ({"require_timing_match":1},{"timestamp_tolerance_ms":True},{"timestamp_tolerance_ms":-1},{"relative_timestamps":"yes"}):
                with self.assertRaisesRegex(ValueError,"timing policy"):compare_encoded_mp4("a","b",**kw)

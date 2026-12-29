import unittest
from unittest.mock import patch
from PIL import Image
from video_engine.decoded_quality import compare_encoded_mp4
class CompareEncodedTests(unittest.TestCase):
    def test_two_streams_and_exact_metric_budget(self):
        frames=[Image.new("RGB",(8,8),(v,v,v)) for v in (40,80)]
        altered=[Image.new("RGB",(8,8),(v,v,v)) for v in (50,90)]
        closed=[]
        def decode(path,*_):
            try:yield from (frames if path=="ref" else altered)
            finally:closed.append(path)
        with patch("video_engine.decoded_quality._metadata",side_effect=lambda p,_:(p,8,8,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=decode) as d:
            r=compare_encoded_mp4("actual","ref",max_decoded_rgb_bytes=768,max_mean_mae=10)
            self.assertEqual(r["mae"],10);self.assertTrue(r["passed"])
            self.assertEqual(r["processed_decoded_rgb_bytes"],768);self.assertEqual(d.call_count,2)
            with self.assertRaisesRegex(ValueError,"Comparison frame limit exceeded"):
                compare_encoded_mp4("actual","ref",max_decoded_rgb_bytes=767)
        self.assertEqual(sorted(closed),["actual","actual","ref","ref"])
    def test_bad_size_or_single_pair_budget_preflight(self):
        with patch("video_engine.decoded_quality._metadata",side_effect=lambda p,_:(p,8,8 if p=="actual" else 16,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=AssertionError("decoded invalid request")):
            with self.assertRaisesRegex(ValueError,"Reference size mismatch"):compare_encoded_mp4("actual","ref")
        with patch("video_engine.decoded_quality._metadata",side_effect=lambda p,_:(p,8,8,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=AssertionError("decoded invalid request")):
            with self.assertRaisesRegex(ValueError,"RGB budget"):compare_encoded_mp4("actual","ref",max_decoded_rgb_bytes=383)

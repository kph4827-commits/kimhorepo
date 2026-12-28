import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_timed_mp4,rgb_difference
class TimedBufferGate(unittest.TestCase):
    def test_mean_and_reuse(self):
        frames=[Image.new("RGB",(4,4),(x,x,x)) for x in (0,10,20)]
        buffers=[]
        def diff(*a,**kw):
            r=rgb_difference(*a,**kw);buffers.append(r);return r
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(f for f in frames)),patch("video_engine.frame_timing._video_pts",side_effect=lambda *a:(t for t in (0.,.041,.082))),patch("video_engine.decoded_quality.rgb_difference",side_effect=diff):
            r=compare_timed_mp4("x",zip((0.,.04,.08),frames),tolerance_ms=3,max_mean_timing_error_ms=.9)
        self.assertEqual(len({id(x) for x in buffers}),1)
        self.assertAlmostEqual(r["mean_timing_error_ms"],1)
        self.assertEqual(r["timing_bad_frames"],0);self.assertFalse(r["passed"])
        with self.assertRaises(ValueError):compare_timed_mp4("x",[],max_mean_timing_error_ms=True)

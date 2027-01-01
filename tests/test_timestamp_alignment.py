import unittest,tempfile,shutil
from pathlib import Path
from video_engine.frame_timing import timestamp_alignment_report
from video_engine.decoded_quality import inspect_mp4
from video_engine.encode import encode_mp4

class TimestampAlignmentTests(unittest.TestCase):
    def test_absolute_relative(self):
        self.assertTrue(timestamp_alignment_report([0,.04,.1],[2,2.04,2.1])["passed"])
        self.assertFalse(timestamp_alignment_report([0,.04,.1],[2,2.04,2.1],relative=False)["passed"])
    def test_counts_and_drift(self):
        r=timestamp_alignment_report([0,.04,.08],[0,.05,.05,.12])
        self.assertEqual(r["reasons"],("frame_count_mismatch","decoded_nonincreasing","timestamp_mismatch"))
        self.assertEqual(r["worst_frame"],2);self.assertAlmostEqual(r["max_error_ms"],30)
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_real_reference(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"video.mp4"
            encode_mp4((bytes([i,40,70,255])*256 for i in range(6)),p,16,16,12)
            r=inspect_mp4(p,reference_timestamps=(i/12 for i in range(6)))
            self.assertTrue(r["timestamp_alignment"]["passed"])

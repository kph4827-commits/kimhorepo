import tempfile,unittest,shutil
from pathlib import Path
from video_engine.frame_timing import timing_report,inspect_frame_timing
from video_engine.encode import encode_mp4
from video_engine.decoded_quality import inspect_mp4

class TimingTests(unittest.TestCase):
    def test_constant_time_and_offset(self):
        r=timing_report((2+i/24 for i in range(7)),expected_fps=24,expected_frames=7)
        self.assertTrue(r["passed"]);self.assertEqual(r["first_pts_seconds"],2)
    def test_bad_cadence(self):
        r=timing_report([0,.1,.1,.3,.5],expected_fps=10,expected_frames=6)
        self.assertEqual(r["nonincreasing"],1)
        self.assertIn("irregular_frame_gap",r["reasons"])
        self.assertIn("cumulative_drift",r["reasons"])
        self.assertIn("frame_count_mismatch",r["reasons"])
    def test_invalid(self):
        for stamps in ([],[float("nan")]):
            with self.assertRaises(ValueError):timing_report(stamps,expected_fps=30)
        with self.assertRaises(ValueError):timing_report([0,1],expected_fps=1,max_frames=1)
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_actual_cfr(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"cfr.mp4"
            encode_mp4((bytes((v,0,0,255))*256 for v in range(12)),p,16,16,12)
            r=inspect_mp4(p,expected_fps=12)
            self.assertTrue(r["timing"]["passed"])
            self.assertEqual(r["timing"]["frames"],12)

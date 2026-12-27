import unittest,tempfile,shutil,subprocess
from pathlib import Path
from video_engine.frame_timing import vfr_timing_report,inspect_vfr_timing
from video_engine.decoded_quality import inspect_mp4

class VFRTimingTests(unittest.TestCase):
    def test_vfr_accepts_variable_cadence(self):
        r=vfr_timing_report([0,.04,.12,.15],min_gap_ms=20,max_gap_ms=100,expected_frames=4)
        self.assertTrue(r["passed"]);self.assertAlmostEqual(r["min_gap_ms"],30)
    def test_vfr_bad_gaps(self):
        r=vfr_timing_report([0,.0001,.0001,.6],min_gap_ms=1,max_gap_ms=100,expected_frames=5)
        self.assertFalse(r["passed"])
        self.assertEqual(r["reasons"],("nonincreasing_pts","short_frame_gap","long_frame_gap","frame_count_mismatch"))
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_actual_vfr(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"vfr.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","color=c=blue:s=32x32:r=25:d=0.24",
                "-vf","setpts=if(lt(N\\,3)\\,N\\,2*N-2)", "-fps_mode","vfr","-c:v","libx264","-y",str(p)],check=True)
            r=inspect_mp4(p,vfr_gap_limits=(20,100))
            self.assertTrue(r["timing"]["passed"])
            self.assertGreater(r["timing"]["max_gap_ms"],r["timing"]["min_gap_ms"])

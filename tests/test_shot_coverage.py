import unittest,tempfile,shutil
from pathlib import Path
from PIL import Image
from video_engine.shot_quality import ShotQualityAccumulator
from video_engine.decoded_quality import compare_timed_mp4
from video_engine.encode import encode_mp4
class ShotCoverageTests(unittest.TestCase):
    def test_coverage_and_distinct_failures(self):
        a=ShotQualityAccumulator([("first",0,.5),("empty",2,3)],min_block_ssim=.8,max_unassigned_fraction=.25,require_all_shots=True)
        a.add(.1,10,30,True,True,.2);a.add(1,0,0,False,False,1)
        r=a.report();c=r["shot_coverage"];self.assertEqual(c["failed_assigned_frames"],1)
        self.assertEqual(c["reasons"],["unassigned_frame_limit","empty_shot"]);self.assertFalse(c["coverage_passed"])
    def test_gap_allowed_by_default(self):
        a=ShotQualityAccumulator([("a",0,.5)]);a.add(1,0,0,False,False)
        self.assertTrue(a.report()["shot_coverage"]["coverage_passed"])
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_global_policy(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"clip.mp4";im=Image.new("RGBA",(16,16),"black")
            encode_mp4((im.tobytes() for _ in range(4)),p,16,16,4)
            refs=[(i/4,im) for i in range(4)]
            r=compare_timed_mp4(p,refs,shot_windows=[("first",0,.5)],max_unassigned_fraction=0)
            self.assertFalse(r["passed"]);self.assertEqual(r["shot_coverage"]["unassigned_fraction"],.5)

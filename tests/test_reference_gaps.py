import unittest,tempfile,shutil
from pathlib import Path
from PIL import Image
from video_engine.encode import encode_mp4
from video_engine.decoded_quality import compare_timed_mp4
from video_engine.shot_quality import ShotQualityAccumulator
class ReferenceGapTests(unittest.TestCase):
    def test_shot_severity(self):
        a=ShotQualityAccumulator([("a",0,1),("b",1,2),("empty",2,3)])
        for i in range(5):a.add(i/5,0,0,False,i==0)
        a.add(1.1,0,0,False,True)
        rows=a.report()["shots"];self.assertEqual([r["severity"] for r in rows],["low","high","unverified"])
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_gap_policy(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"v.mp4";im=Image.new("RGBA",(16,16),"black");encode_mp4((im.tobytes() for _ in range(4)),p,16,16,4)
            refs=[(t,im) for t in (0,.25,1.,1.25)]
            r=compare_timed_mp4(p,refs,tolerance_ms=1000,max_reference_gap_ms=400)
            self.assertFalse(r["passed"]);self.assertEqual(r["reference_gaps"]["excess_intervals"],1);self.assertAlmostEqual(r["reference_gaps"]["total_excess_ms"],350)
            self.assertTrue(compare_timed_mp4(p,refs,tolerance_ms=1000)["passed"])

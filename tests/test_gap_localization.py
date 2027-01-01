import unittest,tempfile
from pathlib import Path
from PIL import Image
from video_engine.encode import encode_mp4
from video_engine.decoded_quality import compare_timed_mp4
from video_engine.shot_quality import ShotQualityAccumulator
class GapLocalizationTests(unittest.TestCase):
    def test_split_excess(self):
        a=ShotQualityAccumulator([("a",0,.4),("b",.5,.8)],high_failure_fraction=.5)
        a.add(.1,0,0,False,False);a.add(.6,0,0,False,False);a.add_gap(.1,.9,100)
        r=a.report();self.assertAlmostEqual(r["shots"][0]["gap_excess_ms"],200)
        self.assertAlmostEqual(r["shots"][1]["gap_excess_ms"],300)
        self.assertAlmostEqual(r["shot_coverage"]["unassigned_gap_excess_ms"],200)
        self.assertFalse(r["shots"][0]["passed"]);self.assertEqual(r["shots"][1]["severity"],"high")
    def test_threshold(self):
        a=ShotQualityAccumulator([("a",0,1)],high_failure_fraction=.6)
        a.add(0,0,0,False,True);a.add(.5,0,0,False,False)
        self.assertEqual(a.report()["shots"][0]["severity"],"low")
    def test_real_mp4_gap_localization(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"v.mp4";im=Image.new("RGBA",(16,16),"black");encode_mp4((im.tobytes() for _ in range(4)),p,16,16,4)
            r=compare_timed_mp4(p,[(t,im) for t in (0,.25,1.,1.25)],tolerance_ms=1000,max_reference_gap_ms=400,shot_windows=[("a",0,.8),("b",.8,1.5)])
            self.assertAlmostEqual(r["shots"][0]["gap_excess_ms"],150)
            self.assertAlmostEqual(r["shots"][1]["gap_excess_ms"],200)

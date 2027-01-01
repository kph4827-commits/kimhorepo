import unittest,tempfile
from pathlib import Path
from PIL import Image
from video_engine.encode import encode_mp4
from video_engine.decoded_quality import compare_timed_mp4
from video_engine.shot_quality import ShotQualityAccumulator
class GapTimelineTests(unittest.TestCase):
    def test_segments_and_limit(self):
        a=ShotQualityAccumulator([("a",0,.4),("b",.5,.8)])
        r=a.add_gap(.1,.9,100,detail_limit=3)
        self.assertEqual([s["shot"] for s in r["segments"]],["a",None,"b"]);self.assertEqual(r["omitted_segments"],1)
    def test_event_cap(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"v.mp4";im=Image.new("RGBA",(16,16),"black");encode_mp4((im.tobytes() for _ in range(4)),p,16,16,4)
            r=compare_timed_mp4(p,[(t,im) for t in (0,.8,1.6,2.4)],tolerance_ms=3000,max_reference_gap_ms=400,shot_windows=[("a",0,1.5)],max_gap_events=1)
            g=r["reference_gaps"];self.assertEqual((g["excess_intervals"],g["omitted_events"]),(3,2))
            self.assertAlmostEqual(g["events"][0]["excess_start_seconds"],.4)
            self.assertEqual(g["events"][0]["shot_segments"]["segments"][0]["shot"],"a")

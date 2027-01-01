import unittest,tempfile,json
from pathlib import Path
from PIL import Image
from video_engine.encode import encode_mp4
from video_engine.quality_report import compare_timed_mp4_report

class QualityReportTests(unittest.TestCase):
    def test_export_and_preserve(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"movie.mp4";dest=Path(d)/"report.json";im=Image.new("RGBA",(16,16),"red")
            encode_mp4((im.tobytes() for _ in range(3)),p,16,16,4)
            refs=[(0,im),(.25,Image.new("RGBA",(16,16),"white")),(.5,im)]
            report=compare_timed_mp4_report(p,refs,dest,shot_windows=[("A",0,.5),("B",.5,.75),("C",.75,1)])
            self.assertFalse(report["passed"]);self.assertEqual(report["summary"]["severity_counts"],{"pass":1,"low":0,"high":1,"unverified":1})
            self.assertEqual(json.loads(dest.read_text()),report)
            prior=dest.read_bytes()
            with self.assertRaises(ValueError):compare_timed_mp4_report(p,refs[:1],dest)
            self.assertEqual(dest.read_bytes(),prior)
            with self.assertRaises(ValueError):compare_timed_mp4_report(p,refs,p)
            print("QUALITY",report["summary"])

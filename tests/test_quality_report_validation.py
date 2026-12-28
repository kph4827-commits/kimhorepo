import copy,tempfile,unittest,json
from pathlib import Path
from PIL import Image
from video_engine.encode import encode_mp4
from video_engine.quality_report import compare_timed_mp4_report,validate_quality_report,write_quality_regression_report
class QualityValidationTests(unittest.TestCase):
    def test_atomic_export_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"v.mp4";dest=Path(d)/"report.json";export=Path(d)/"regression.json"
            a=Image.new("RGBA",(16,16),(80,80,80,255));b=Image.new("RGBA",(16,16),(85,85,85,255))
            def report(im):
                encode_mp4((im.tobytes() for _ in range(2)),p,16,16,4)
                return compare_timed_mp4_report(p,[(0,a),(.25,a)],dest,shot_windows=[("A",0,.5)],max_frame_mae=10)
            x,y=report(a),report(b)
            self.assertTrue(validate_quality_report(x));q=write_quality_regression_report(x,y,export,max_mae_increase=2)
            self.assertFalse(q["result"]["passed"]);self.assertEqual(json.loads(export.read_text()),q)
            prior=export.read_bytes()
            for bad in ("summary","timeline","coverage"):
                z=copy.deepcopy(y)
                if bad=="summary":z["summary"]["frames"]+=1
                elif bad=="timeline":z["timeline"][0]["frames"]+=1
                else:z["comparison"]["shot_coverage"]["assigned_frames"]+=1
                with self.assertRaises(ValueError):write_quality_regression_report(x,z,export)
                self.assertEqual(export.read_bytes(),prior)
            print("QA_EXPORT",q["result"]["metric_deltas"])
    def test_no_shots(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"v.mp4";dest=Path(d)/"r.json";im=Image.new("RGBA",(16,16),"red")
            encode_mp4([im.tobytes()],p,16,16,4)
            self.assertTrue(validate_quality_report(compare_timed_mp4_report(p,[(0,im)],dest)))

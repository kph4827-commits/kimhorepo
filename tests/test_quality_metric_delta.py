import tempfile,unittest,copy
from pathlib import Path
from PIL import Image
from video_engine.encode import encode_mp4
from video_engine.quality_report import compare_timed_mp4_report,compare_quality_reports
class QualityMetricDeltaTests(unittest.TestCase):
    def test_actual_below_absolute_limit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"v.mp4";r=Path(d)/"r.json";a=Image.new("RGBA",(16,16),(80,80,80,255));b=Image.new("RGBA",(16,16),(85,85,85,255))
            refs=[(0,a),(.25,a)]
            def report(im):
                encode_mp4((im.tobytes() for _ in range(2)),p,16,16,4)
                return compare_timed_mp4_report(p,refs,r,max_frame_mae=10,shot_windows=[("A",0,.5)])
            before,after=report(a),report(b)
            self.assertTrue(before["passed"] and after["passed"])
            delta=compare_quality_reports(before,after,max_mae_increase=2)
            self.assertFalse(delta["passed"]);self.assertEqual(delta["metric_deltas"][0]["regressions"],["max_frame_mae"])
            print("QA_DELTA",delta["metric_deltas"])
    def test_invalid_gate(self):
        # Valid report requirement is earlier than gate validation.
        with self.assertRaises(ValueError):compare_quality_reports({},{} ,max_mae_increase=-1)

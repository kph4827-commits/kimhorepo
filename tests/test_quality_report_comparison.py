import tempfile,unittest
from pathlib import Path
from PIL import Image
from video_engine.encode import encode_mp4
from video_engine.quality_report import compare_timed_mp4_report,compare_quality_reports
class QualityReportComparisonTests(unittest.TestCase):
    def test_real_regression_and_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"a.mp4";b=root/"b.mp4";report=root/"report.json"
            red=Image.new("RGBA",(16,16),"red");white=Image.new("RGBA",(16,16),"white")
            encode_mp4((im.tobytes() for im in [red,red,red]),a,16,16,4)
            encode_mp4((im.tobytes() for im in [white,red,red]),b,16,16,4)
            refs=[(0,red),(.25,red),(.5,red)];options={"shot_windows":[("A",0,.5),("B",.5,.75)]}
            x=compare_timed_mp4_report(a,refs,report,**options);y=compare_timed_mp4_report(b,refs,report,**options)
            r=compare_quality_reports(x,y);self.assertFalse(r["passed"]);self.assertEqual(r["new_failures"],["A"])
            self.assertTrue(r["global_regression"]);self.assertTrue(compare_quality_reports(x,x)["passed"])
            z=compare_timed_mp4_report(a,refs,report,**options,max_frame_mae=9)
            with self.assertRaises(ValueError):compare_quality_reports(x,z)
            z=compare_timed_mp4_report(a,[(0,white),*refs[1:]],report,**options)
            with self.assertRaises(ValueError):compare_quality_reports(x,z)
            print("QA_COMPARISON",r)
    def test_old_report_rejected(self):
        with self.assertRaises(ValueError):compare_quality_reports({"schema_version":1},{})

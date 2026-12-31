import copy,tempfile,unittest
from pathlib import Path
import test_root_damping
from video_engine.damping_report import write_damping_suite_report,compare_damping_reports
class DampingRegressionTests(unittest.TestCase):
    def test_gates(self):
        with tempfile.TemporaryDirectory() as d:
            a=write_damping_suite_report([("wide",test_root_damping.RootDampingTests().pair(0))],1280,720,Path(d)/"r.json",candidates=(0,.65))
            self.assertTrue(compare_damping_reports(a,a)["passed"])
            b=copy.deepcopy(a);m=b["evaluation"]["cases"][0]["selected_metrics"]
            m["travel_px"]*=1.2;m["clamped_samples"]+=2;m["contact_phases_seconds"][0]+=.1
            r=compare_damping_reports(a,b);self.assertEqual(set(r["cases"][0]["reasons"]),{"travel_increase","clamp_increase","contact_shift"})
            b["input_sha256"]="changed"
            with self.assertRaises(ValueError):compare_damping_reports(a,b)
            print("DAMPING_REGRESSION",r)

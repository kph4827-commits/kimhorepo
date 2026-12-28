import unittest,tempfile,json
from pathlib import Path
from dataclasses import replace
import test_root_damping
from video_engine.duel_contact import RootBeat
from video_engine.damping_report import write_damping_suite_report
class DampingReportTests(unittest.TestCase):
    def test_deterministic_output(self):
        a=test_root_damping.RootDampingTests().pair(0)
        b=replace(a,root_beats=(RootBeat(0,0,0),RootBeat(.45,-10,15),RootBeat(.85,28,-18),RootBeat(1.4,-20,-3),RootBeat(2,0,0)))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"r.json";cases=[("wide",a),("compact",b)]
            r=write_damping_suite_report(cases,1280,720,p,candidates=(0,.65,.8))
            first=p.read_bytes();self.assertEqual(r,json.loads(first));self.assertTrue(r["evaluation"]["passed"])
            self.assertEqual(r,write_damping_suite_report(cases,1280,720,p,candidates=(0,.65,.8)));self.assertEqual(first,p.read_bytes())
            for row in r["evaluation"]["cases"]:
                x,y=row["baseline_metrics"],row["selected_metrics"]
                self.assertEqual(len(x["contact_phases_seconds"]),len(y["contact_phases_seconds"]))
                self.assertLessEqual(y["travel_px"],x["travel_px"]*.25)
            print("DAMPING_REPORT",[(x["case"],x["baseline_metrics"],x["selected_metrics"]) for x in r["evaluation"]["cases"]])
    def test_identity_changes(self):
        a=test_root_damping.RootDampingTests().pair(0)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"r.json"
            r=write_damping_suite_report([("a",a)],1280,720,p,candidates=(0,.65))
            b=write_damping_suite_report([("a",a)],1280,720,p,candidates=(0,.65),target_reduction=.8)
            self.assertNotEqual(r["input_sha256"],b["input_sha256"])

import unittest
from dataclasses import replace
from video_engine.planted_feet import evaluate_damping_suite
from video_engine.duel_contact import RootBeat
import test_root_damping

class DampingSuiteTests(unittest.TestCase):
    def test_real_patterns(self):
        a=test_root_damping.RootDampingTests().pair(0)
        b=replace(a,root_beats=(RootBeat(0,0,0),RootBeat(.45,-10,15),RootBeat(.85,28,-18),RootBeat(1.4,-20,-3),RootBeat(2,0,0)))
        styles,r=evaluate_damping_suite([("wide",a),("compact",b)],1280,720,candidates=(0,.65,.7,.8))
        self.assertTrue(r["passed"]);self.assertEqual(r["case_count"],2);self.assertEqual(set(styles),{"wide","compact"})
        for row in r["cases"]:
            if row["passed"]:self.assertEqual(row["baseline_contacts"],row["selected_contacts"])
            else:self.assertEqual(row["selected_damping"],0)
        print("DAMPING",[(row["case"],row["passed"],row["baseline_contacts"],row["selected_damping"]) for row in r["cases"]])
    def test_insufficient_contacts(self):
        a=test_root_damping.RootDampingTests().pair(.8)
        styles,r=evaluate_damping_suite([("a",a)],1280,720,candidates=(0,.65),min_contacts=20)
        self.assertFalse(r["passed"]);self.assertEqual(styles["a"].root_damping,0)
        self.assertEqual(r["cases"][0]["reason"],"insufficient_baseline_contacts")
    def test_duplicate(self):
        a=test_root_damping.RootDampingTests().pair(0)
        with self.assertRaises(ValueError):evaluate_damping_suite([("a",a),("a",a)],1280,720,candidates=(0,))

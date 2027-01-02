import unittest,copy
import test_benchmark_regression
from video_engine.benchmark_regression import compare_benchmark_reports,historical_benchmark_baseline
class DispersionGateTests(unittest.TestCase):
    def sample(self,mad):
        a=test_benchmark_regression.RegressionTests().sample();a["scenes"][0]["measurements"][0]["median_absolute_deviation_seconds"]=mad;return a
    def test_noisy_inconclusive(self):
        a=self.sample(.01);b=self.sample(.5);b["scenes"][0]["measurements"][0]["median_seconds"]=1.3
        r=compare_benchmark_reports(a,b,max_relative_mad=.1);self.assertFalse(r["passed"]);self.assertTrue(r["inconclusive"])
        self.assertTrue(r["comparisons"][0]["timing_inconclusive"])
    def test_size_remains_decisive(self):
        a=self.sample(.01);b=self.sample(.5);b["scenes"][0]["measurements"][0]["median_output_bytes"]=200
        self.assertEqual(compare_benchmark_reports(a,b,max_relative_mad=.1)["comparisons"][0]["regressions"],("size",))
    def test_legacy_and_history(self):
        a=self.sample(.01);b=self.sample(None)
        self.assertTrue(compare_benchmark_reports(a,b)["passed"])
        self.assertTrue(compare_benchmark_reports(a,b,max_relative_mad=.1)["inconclusive"])
        self.assertTrue(compare_benchmark_reports(historical_benchmark_baseline([a,a,a]),a,max_relative_mad=.1)["inconclusive"])

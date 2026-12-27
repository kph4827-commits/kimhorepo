import unittest,copy
from video_engine.benchmark_regression import historical_benchmark_baseline,compare_benchmark_reports
import test_benchmark_regression
class HistoricalBenchmarkTests(unittest.TestCase):
    def sample(self,t):
        a=test_benchmark_regression.RegressionTests().sample();a["scenes"][0]["measurements"][0]["median_seconds"]=t;return a
    def test_median_outlier(self):
        a,b,c=[self.sample(t) for t in (1.,1.1,9.)];r=historical_benchmark_baseline([a,b,c])
        self.assertEqual(r["historical_runs"],3);self.assertEqual(r["scenes"][0]["measurements"][0]["median_seconds"],1.1)
        self.assertTrue(compare_benchmark_reports(r,a)["passed"]);self.assertFalse(compare_benchmark_reports(r,c)["passed"])
    def test_mismatch(self):
        a=self.sample(1);b=copy.deepcopy(a);b["scenes"][0]["measurements"][0]["input_sha256"]="other"
        with self.assertRaises(ValueError):historical_benchmark_baseline([a,a,b])
    def test_min_reports(self):
        with self.assertRaises(ValueError):historical_benchmark_baseline([self.sample(1)]*2)

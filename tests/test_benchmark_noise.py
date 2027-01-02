import unittest,copy
import test_benchmark_regression
from video_engine.benchmark_report import benchmark_environment,benchmark_load_sample
from video_engine.benchmark_regression import compare_benchmark_reports
class BenchmarkNoiseTests(unittest.TestCase):
    def test_absolute_noise_floor(self):
        a=test_benchmark_regression.RegressionTests().sample();b=copy.deepcopy(a)
        b["scenes"][0]["measurements"][0]["median_seconds"]=1.21
        self.assertFalse(compare_benchmark_reports(a,b)["passed"])
        self.assertTrue(compare_benchmark_reports(a,b,time_noise_seconds=.25)["passed"])
        b["scenes"][0]["measurements"][0]["median_output_bytes"]=200
        self.assertEqual(compare_benchmark_reports(a,b,time_noise_seconds=.25)["comparisons"][0]["regressions"],("size",))
    def test_load_not_identity(self):
        a=test_benchmark_regression.RegressionTests().sample();b=copy.deepcopy(a);a["host_load"]={"load_average_1_5_15m":[1,2,3]};b["host_load"]={"load_average_1_5_15m":[4,5,6]}
        self.assertTrue(compare_benchmark_reports(a,b)["passed"])
        self.assertIn("cpu_affinity",benchmark_environment());self.assertIn("load_average_1_5_15m",benchmark_load_sample())

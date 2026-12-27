import unittest,copy
from video_engine.benchmark_regression import compare_benchmark_reports
class RegressionTests(unittest.TestCase):
    def sample(self):
        return {"schema_version":1,"environment":{"platform":"test"},"scenes":[{"name":"test","width":16,"height":16,"fps":2,"measurements":[{"profile":{"crf":23,"preset":"fast"},"frames":2,"repetitions":2,"input_sha256":"hash","median_seconds":1.,"median_output_bytes":100,"rgb_quality":{"median_mse":2.}}]}]}
    def test_thresholds(self):
        a=self.sample();b=copy.deepcopy(a);m=b["scenes"][0]["measurements"][0]
        self.assertTrue(compare_benchmark_reports(a,b)["passed"])
        m.update(median_seconds=1.21,median_output_bytes=110);m["rgb_quality"]["median_mse"]=3.5
        r=compare_benchmark_reports(a,b);self.assertFalse(r["passed"]);self.assertEqual(r["comparisons"][0]["regressions"],("time","mse"))
    def test_mismatched_input(self):
        a=self.sample();b=copy.deepcopy(a);b["scenes"][0]["measurements"][0]["input_sha256"]="changed"
        with self.assertRaises(ValueError):compare_benchmark_reports(a,b)
        b=copy.deepcopy(a);b["environment"]["platform"]="other"
        with self.assertRaises(ValueError):compare_benchmark_reports(a,b)
    def test_invalid_measurement(self):
        a=self.sample();b=copy.deepcopy(a);b["scenes"][0]["measurements"][0]["median_seconds"]=float("nan")
        with self.assertRaises(ValueError):compare_benchmark_reports(a,b)

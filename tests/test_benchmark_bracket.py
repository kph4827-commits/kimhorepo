import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from video_engine.benchmark_report import run_benchmark_report
from video_engine.encoding_suite import BenchmarkScene
from video_engine.encode import CPUEncodingProfile
from video_engine.encoding_benchmark import benchmark_repeated,EncodingMeasurement
class BenchmarkBracketTests(unittest.TestCase):
    def test_dispersion(self):
        p=CPUEncodingProfile();runs=[(EncodingMeasurement(p,2,100,t,"h"),) for t in (1.,2.,10.)]
        with patch("video_engine.encoding_benchmark.benchmark_encoding",side_effect=runs):
            r=benchmark_repeated(lambda:(),[p],width=16,height=16,fps=2,repetitions=3)
        self.assertEqual(r[0].median_absolute_deviation_seconds,1)
    def test_run_report(self):
        p=CPUEncodingProfile()
        with tempfile.TemporaryDirectory() as d:
            r=run_benchmark_report([BenchmarkScene("a",lambda:(b"x"*1024 for _ in range(2)),16,16,2)],[p],Path(d)/"r.json",repetitions=2)
            self.assertEqual(r["run_load"]["before"]["sampled_at"],"before_suite")
            self.assertEqual(r["run_load"]["after"]["sampled_at"],"after_suite")
            self.assertGreaterEqual(r["scenes"][0]["measurements"][0]["median_absolute_deviation_seconds"],0)

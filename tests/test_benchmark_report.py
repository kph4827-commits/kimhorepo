import unittest,tempfile,json
from pathlib import Path
from video_engine.encoding_suite import SceneBenchmark,ProfileSummary
from video_engine.encoding_benchmark import RepeatedEncodingMeasurement,RepeatedRGBQuality
from video_engine.encode import CPUEncodingProfile
from video_engine.benchmark_report import write_benchmark_report,benchmark_environment

class BenchmarkReportTests(unittest.TestCase):
    def test_atomic_json(self):
        p=CPUEncodingProfile()
        rows=[SceneBenchmark("장면",(RepeatedEncodingMeasurement(p,2,2,.1,.09,.11,100,"hash",RepeatedRGBQuality(0,0,None,0)),),16,16,2)]
        summary=[ProfileSummary(p,1,2,.1,100,0,None)]
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"report.json";r=write_benchmark_report(rows,summary,path,environment={"test":True})
            self.assertEqual(json.loads(path.read_text()),r)
            self.assertIsNone(r["profiles"][0]["aggregate_psnr_db"])
            self.assertEqual(r["scenes"][0]["width"],16)
            with self.assertRaises(ValueError):write_benchmark_report(rows,summary,path,environment={"bad":float("nan")})
            self.assertEqual(json.loads(path.read_text()),r)
    def test_environment(self):
        self.assertIn("logical_cpu_count",benchmark_environment())

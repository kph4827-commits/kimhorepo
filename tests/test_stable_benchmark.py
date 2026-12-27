import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from video_engine.benchmark_report import run_stable_benchmark_report
import test_benchmark_dispersion_gate

class StableBenchmarkTests(unittest.TestCase):
    def test_retry_until_stable(self):
        noisy=test_benchmark_dispersion_gate.DispersionGateTests().sample(.5)
        quiet=test_benchmark_dispersion_gate.DispersionGateTests().sample(.01)
        with tempfile.TemporaryDirectory() as d,patch("video_engine.benchmark_report.run_benchmark_report",side_effect=[noisy,quiet]):
            dest=Path(d)/"report.json";r=run_stable_benchmark_report([],[],dest)
            self.assertEqual(r["stability"]["status"],"stable");self.assertEqual(len(r["stability"]["attempts"]),2)
            self.assertEqual(json.loads(dest.read_text()),r)
    def test_inconclusive_and_identity(self):
        noisy=test_benchmark_dispersion_gate.DispersionGateTests().sample(.5)
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/"report.json"
            with patch("video_engine.benchmark_report.run_benchmark_report",return_value=noisy):
                r=run_stable_benchmark_report([],[],dest,max_suites=1)
            self.assertEqual(r["stability"]["status"],"inconclusive")
            prior=dest.read_bytes();changed=copy.deepcopy(noisy);changed["scenes"][0]["width"]+=2
            with patch("video_engine.benchmark_report.run_benchmark_report",side_effect=[noisy,changed]):
                with self.assertRaisesRegex(ValueError,"identity"):run_stable_benchmark_report([],[],dest)
            self.assertEqual(dest.read_bytes(),prior)
    def test_real(self):
        from video_engine.encoding_suite import BenchmarkScene
        from video_engine.encode import CPUEncodingProfile
        with tempfile.TemporaryDirectory() as d:
            s=BenchmarkScene("smoke",lambda:iter([bytes([20,60,100,255])*256]*2),16,16,2)
            r=run_stable_benchmark_report([s],[CPUEncodingProfile()],Path(d)/"r.json",max_suites=1,max_relative_mad=1)
            self.assertIn(r["stability"]["status"],("stable","inconclusive"))
            print("BENCHMARK",r["stability"])

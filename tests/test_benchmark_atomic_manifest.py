import tempfile,unittest,json,subprocess,sys
from pathlib import Path
from PIL import Image
from video_engine.benchmark_manifest import load_benchmark_manifest
class BenchmarkAtomicManifestTests(unittest.TestCase):
    def test_preflight_and_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"a.png";b=root/"b.png";m=root/"m.json"
            Image.new("RGBA",(16,16),"red").save(a);Image.new("RGBA",(32,16),"red").save(b)
            m.write_text(json.dumps({"scenes":[{"name":"a","fps":4,"frames":["a.png","b.png"]}]}))
            with self.assertRaises(ValueError):load_benchmark_manifest(m)
            Image.new("RGBA",(16,16),"blue").save(b);scenes,_=load_benchmark_manifest(m)
            Image.new("RGBA",(16,16),"green").save(b)
            with self.assertRaisesRegex(ValueError,"changed"):list(scenes[0].frame_factory())
    def test_atomic_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"a.json";b=root/"b.json";im=root/"a.png";m=root/"m.json"
            Image.new("RGBA",(16,16),"red").save(im)
            m.write_text(json.dumps({"scenes":[{"name":"a","fps":4,"frames":["a.png","a.png"]}]}))
            def run(dest,*args):
                return subprocess.run([sys.executable,"-m","video_engine.benchmark_cli",str(dest),"--scene-manifest",str(m),"--max-suites","1","--max-relative-mad","1",*args],capture_output=True,text=True,timeout=30)
            self.assertEqual(run(a).returncode,0)
            self.assertEqual(run(b,"--baseline",str(a),"--max-time-increase","10").returncode,0)
            report=json.loads(b.read_text());self.assertTrue(report["baseline_comparison"]["passed"]);self.assertEqual(report["manifest_provenance"]["scene_count"],1)
            prior=b.read_bytes();Image.new("RGBA",(16,16),"green").save(im)
            self.assertEqual(run(b,"--baseline",str(a)).returncode,2);self.assertEqual(b.read_bytes(),prior)
            print("ATOMIC_BENCH",report["baseline_comparison"]["passed"],"preserved on identity mismatch")

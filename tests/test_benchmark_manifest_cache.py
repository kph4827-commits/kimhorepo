import tempfile,unittest,json,copy,subprocess,sys
from pathlib import Path
from PIL import Image
from video_engine.benchmark_manifest import load_benchmark_manifest
from video_engine.benchmark_regression import compare_benchmark_reports
class ManifestCacheTests(unittest.TestCase):
    def test_budget_and_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"a.png";m=root/"m.json";Image.new("RGBA",(16,16),"red").save(a)
            m.write_text(json.dumps({"scenes":[{"name":"a","fps":4,"frames":["a.png","a.png"]}]}))
            with self.assertRaisesRegex(ValueError,"budget"):load_benchmark_manifest(m,cache_bytes=1024)
            meta={};scenes,_=load_benchmark_manifest(m,cache_bytes=2048,details=meta)
            self.assertEqual(meta["cached_bytes"],2048);self.assertEqual(len(list(scenes[0].frame_factory())),2)
            Image.new("RGBA",(16,16),"blue").save(a)
            with self.assertRaisesRegex(ValueError,"changed"):list(scenes[0].frame_factory())
    def test_real_cached_report(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"a.png";m=root/"m.json";r=root/"r.json";Image.new("RGBA",(16,16),"red").save(a)
            m.write_text(json.dumps({"scenes":[{"name":"a","fps":4,"frames":["a.png","a.png"]}]}))
            p=subprocess.run([sys.executable,"-m","video_engine.benchmark_cli",str(r),"--scene-manifest",str(m),"--cache-mib","1","--max-suites","1","--max-relative-mad","1"],capture_output=True,text=True,timeout=30)
            self.assertEqual(p.returncode,0,p.stderr);report=json.loads(r.read_text())
            self.assertEqual(report["manifest_provenance"]["cached_bytes"],2048)
            self.assertTrue(compare_benchmark_reports(report,report)["passed"])
            changed=copy.deepcopy(report);changed["manifest_provenance"]["input_mode"]="stream"
            with self.assertRaisesRegex(ValueError,"input mode"):compare_benchmark_reports(report,changed)
            print("CACHE",report["manifest_provenance"])

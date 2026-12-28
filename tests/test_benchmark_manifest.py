import unittest,tempfile,json,subprocess,sys
from pathlib import Path
from PIL import Image
from video_engine.benchmark_manifest import load_benchmark_manifest
class BenchmarkManifestTests(unittest.TestCase):
    def test_manifest_and_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);image=root/"frame.png";Image.new("RGBA",(16,16),"red").save(image)
            manifest=root/"scene.json";manifest.write_text(json.dumps({"scenes":[{"name":"one","fps":4,"frames":["frame.png","frame.png"]}]}))
            scenes,sources=load_benchmark_manifest(manifest);self.assertEqual(len(list(scenes[0].frame_factory())),2)
            a=root/"a.json";b=root/"b.json"
            def cli(dest,*opts):
                return subprocess.run([sys.executable,"-m","video_engine.benchmark_cli",str(dest),"--scene-manifest",str(manifest),"--max-suites","1","--max-relative-mad","1",*opts],text=True,capture_output=True,timeout=30)
            first=cli(a);self.assertEqual(first.returncode,0,first.stderr)
            second=cli(b,"--baseline",str(a),"--max-time-increase","10");self.assertEqual(second.returncode,0,second.stderr)
            self.assertTrue(json.loads(second.stdout)["comparison"]["passed"])
            self.assertEqual(cli(image).returncode,2);self.assertTrue(image.exists())
            print("MANIFEST_CLI",json.loads(second.stdout)["comparison"]["passed"])
    def test_escape(self):
        with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as outside:
            root=Path(d);p=Path(outside)/"x.png";Image.new("RGBA",(16,16)).save(p)
            (root/"linked.png").symlink_to(p)
            m=root/"m.json";m.write_text(json.dumps({"scenes":[{"name":"x","fps":4,"frames":["linked.png"]}]}))
            with self.assertRaises(ValueError):load_benchmark_manifest(m)

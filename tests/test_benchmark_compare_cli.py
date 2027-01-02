import tempfile,unittest,json,subprocess,sys,copy
from pathlib import Path
from PIL import Image
from video_engine.benchmark_manifest import load_benchmark_manifest
from video_engine.benchmark_report import run_stable_benchmark_report
from video_engine.encode import CPUEncodingProfile
class OfflineBenchmarkTests(unittest.TestCase):
    def test_mixed_scenes_actual(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=root/"m.json";a=root/"a.json";b=root/"b.json";out=root/"out.json"
            Image.new("RGBA",(16,16),"red").save(root/"a.png");Image.new("RGBA",(32,16),"blue").save(root/"b.png")
            m.write_text(json.dumps({"scenes":[{"name":"a","fps":4,"frames":["a.png","a.png"]},{"name":"b","fps":5,"frames":["b.png","b.png","b.png"]}]}))
            scenes,_=load_benchmark_manifest(m)
            report=run_stable_benchmark_report(scenes,[CPUEncodingProfile()],a,max_suites=1,max_relative_mad=1)
            b.write_text(json.dumps(report))
            def run(*args):return subprocess.run([sys.executable,"-m","video_engine.benchmark_compare_cli",str(a),str(b),str(out),"--max-relative-mad","1",*args],capture_output=True,text=True,timeout=30)
            self.assertEqual(run().returncode,0)
            changed=copy.deepcopy(report);changed["scenes"][0]["measurements"][0]["median_output_bytes"]*=2;b.write_text(json.dumps(changed))
            self.assertEqual(run().returncode,4);reg=json.loads(out.read_text())
            prior=out.read_bytes();changed["manifest_provenance"]={"input_mode":"cached_preflight"};b.write_text(json.dumps(changed))
            self.assertEqual(run().returncode,2);self.assertEqual(prior,out.read_bytes())
            self.assertEqual(len(reg["result"]["comparisons"]),2)
            print("OFFLINE_BENCH",[(x["scene"],x["status"]) for x in reg["result"]["comparisons"]])

import tempfile,unittest,subprocess,sys,json
from pathlib import Path
from PIL import Image
from video_engine.encode import encode_mp4
from video_engine.quality_report import compare_timed_mp4_report
class QualityCLITests(unittest.TestCase):
    def test_cli_outcomes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);v=root/"v.mp4";a=root/"a.json";b=root/"b.json";dest=root/"r.json"
            red=Image.new("RGBA",(16,16),"red");white=Image.new("RGBA",(16,16),"white")
            def report(img,p,windows):
                encode_mp4([img.tobytes()],v,16,16,4)
                return compare_timed_mp4_report(v,[(0,red)],p,shot_windows=windows)
            def run(*opts,destination=dest):
                return subprocess.run([sys.executable,"-m","video_engine.quality_report_cli",str(a),str(b),str(destination),*opts],capture_output=True,text=True,timeout=30)
            windows=[("a",0,.25)];report(red,a,windows);report(red,b,windows)
            self.assertEqual(run().returncode,0)
            report(white,b,windows);self.assertEqual(run().returncode,4)
            before=dest.read_bytes();self.assertEqual(run(destination=a).returncode,2);self.assertEqual(dest.read_bytes(),before)
            windows=[("a",0,.25),("empty",.25,.5)];report(red,a,windows);report(red,b,windows)
            self.assertEqual(run().returncode,3)
            print("QA_CLI",json.loads(run().stdout))

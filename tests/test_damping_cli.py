import tempfile,unittest,json,subprocess,sys
from pathlib import Path
from video_engine.damping_cli import original_cases,render_smoke
class DampingCLITests(unittest.TestCase):
    def test_cli_and_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/"a.json";b=Path(d)/"b.json"
            for args in ([str(a)],[str(b),"--baseline",str(a)]):
                r=subprocess.run([sys.executable,"-m","video_engine.damping_cli",*args],capture_output=True,text=True,timeout=30)
                self.assertEqual(r.returncode,0,r.stderr)
            self.assertTrue(json.loads(b.read_text())["regression"]["passed"])
    def test_real_renders(self):
        r=render_smoke(original_cases(),seconds=2)
        self.assertTrue(r["passed"]);self.assertEqual(len(r["renders"]),4)
        print("DUEL_SMOKE",r)

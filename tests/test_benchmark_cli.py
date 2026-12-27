import contextlib,io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from video_engine.benchmark_cli import main
class BenchmarkCLITests(unittest.TestCase):
    def call(self,args):
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):return main(args)
    def test_exit_codes(self):
        for state,code in [("stable",0),("inconclusive",3)]:
            with patch("video_engine.benchmark_cli.run_stable_benchmark_report",return_value={"stability":{"status":state}}):
                self.assertEqual(self.call(["unused.json"]),code)
        self.assertEqual(self.call(["unused.json","--width","17"]),2)
    def test_real_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"report.json"
            code=self.call([str(p),"--width","16","--height","16","--frames","2","--max-suites","1","--max-relative-mad","1"])
            r=json.loads(p.read_text());self.assertIn(code,(0,3));self.assertEqual(code,0 if r["stability"]["status"]=="stable" else 3)
            self.assertEqual(r["scenes"][0]["measurements"][0]["frames"],2)
            print("CLI",r["stability"])

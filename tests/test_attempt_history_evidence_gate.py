import json,os,tempfile,unittest
from pathlib import Path
from video_engine.attempt_history import write_attempt_history_report
from video_engine.attempt_history_compare import main
class EvidenceGateTests(unittest.TestCase):
    def test_actual_log_observation_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);logs=root/"logs";logs.mkdir()
            rid="a"*32;p=logs/f"render-attempt-{rid}.json"
            p.write_text(json.dumps({"schema_version":1,"run_id":rid,"status":"completed","attempts":[{"attempt":1,"status":"encoder_failure","elapsed_seconds":1,"backoff_seconds":0},{"attempt":2,"status":"completed","elapsed_seconds":1,"backoff_seconds":0}]}))
            os.utime(p,(120,120))
            a=root/"a.json";out=root/"out.json";write_attempt_history_report(logs,a,bucket_seconds=60)
            args=[str(a),str(a),str(out),"--compact-trend","--min-bucket-coverage","1"]
            self.assertEqual(main(args+["--min-retried-runs","2"]),3)
            self.assertEqual(json.loads(out.read_text())["evidence_gate"]["reasons"],["retried_runs_below_floor"])
            self.assertEqual(main(args+["--min-retried-runs","1"]),0)

import tempfile,unittest,os,json,copy
from pathlib import Path
from video_engine.attempt_history import write_attempt_history_report
from video_engine.attempt_history_compare import compare_attempt_history_snapshots,main

class AttemptHistoryComparisonTests(unittest.TestCase):
    def test_real_snapshot_buckets_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);logs=root/"logs";logs.mkdir();a=root/"a.json";b=root/"b.json";out=root/"cmp.json"
            def log(i,mtime,status):
                rid=str(i)*32;p=logs/f"render-attempt-{rid}.json"
                p.write_text(json.dumps({"schema_version":1,"run_id":rid,"status":status,"attempts":[{"attempt":1,"status":"encoder_failure","elapsed_seconds":1,"backoff_seconds":0},{"attempt":2,"status":status,"elapsed_seconds":1,"backoff_seconds":0}]}));os.utime(p,(mtime,mtime))
                return p
            first=log(1,100,"completed");log(2,200,"encoder_failure")
            old=write_attempt_history_report(logs,a,bucket_seconds=120)
            first.unlink();log(3,200,"completed");log(4,300,"completed")
            current=write_attempt_history_report(logs,b,bucket_seconds=120)
            r=compare_attempt_history_snapshots(old,current)
            self.assertEqual([x["status"] for x in r["buckets"]],["missing_current","comparable","missing_baseline"])
            self.assertAlmostEqual(r["buckets"][1]["recovery_rate_delta"],.5)
            summary=r["matched_summary"];self.assertEqual(summary["matched_buckets"],1);self.assertAlmostEqual(summary["bucket_coverage"],1/3)
            self.assertEqual(summary["baseline"]["retried_terminal_runs"],1);self.assertEqual(summary["current"]["retried_terminal_runs"],2)
            self.assertEqual(summary["recovery_rate_delta"],.5)
            self.assertAlmostEqual(summary["current"]["observed_run_coverage"],2/3)
            self.assertIsNone(r["buckets"][0]["run_count_deltas"])
            self.assertEqual(main([str(a),str(b),str(out)]),3)
            self.assertEqual(main([str(b),str(b),str(out)]),0)
            prior=out.read_bytes();bad=copy.deepcopy(current);bad["mtime_buckets"][0]["runs"]["completed"]+=1;b.write_text(json.dumps(bad))
            self.assertEqual(main([str(a),str(b),str(out)]),2);self.assertEqual(out.read_bytes(),prior)
            with self.assertRaises(ValueError):compare_attempt_history_snapshots(old,dict(current,bucket_seconds=60))
            print("HISTORY_COMPARE",r["status"],r["buckets"][1]["recovery_rate_delta"])

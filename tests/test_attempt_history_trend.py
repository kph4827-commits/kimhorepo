import unittest
from video_engine.attempt_history_compare import export_attempt_history_trend
from video_engine.attempt_log_retention import _TERMINAL
def snapshot(starts):
    counts=dict.fromkeys(_TERMINAL|{"running","retry_wait"},0);counts["completed"]=1
    rows=[dict(start_epoch=t,end_epoch=t+60,runs=dict(counts),retried_terminal_runs=1,recovered_runs=1,recovery_rate=1) for t in starts]
    return dict(schema_version=1,read_only=True,bucket_seconds=60,mtime_window={"since_inclusive":None,"until_exclusive":None},
                runs={k:v*len(rows) for k,v in counts.items()},retried_terminal_runs=len(rows),recovered_runs=len(rows),
                recovery_rate=1 if rows else None,mtime_buckets=rows)
class TrendTests(unittest.TestCase):
    def test_sparse(self):
        r=export_attempt_history_trend(snapshot([0,120]),snapshot([120,240]))
        self.assertEqual([b["start_epoch"] for b in r["buckets"]],[0,120,240])
        self.assertIsNone(r["buckets"][0]["current"]);self.assertIsNone(r["buckets"][2]["baseline"])
        self.assertEqual(r["buckets"][1]["baseline"]["recovery_rate"],1)
        self.assertAlmostEqual(r["coverage"]["bucket_coverage"],1/3)
    def test_empty(self):
        r=export_attempt_history_trend(snapshot([]),snapshot([]))
        self.assertEqual(r["buckets"],[]);self.assertIsNone(r["coverage"]["bucket_coverage"])

import unittest
from test_attempt_history_trend import snapshot
from video_engine.attempt_history_compare import export_attempt_history_trend
class MatchedRunCoverageTests(unittest.TestCase):
    def test_coverage_gate(self):
        r=export_attempt_history_trend(snapshot([0,120]),snapshot([120,240]),min_matched_run_coverage=.75)
        self.assertIn("matched_run_coverage_below_floor",r["evidence_gate"]["reasons"])
        self.assertIsNone(r["buckets"][0]["recovery_rate_delta"])
        self.assertEqual(r["buckets"][1]["recovery_rate_delta"],0)
    def test_invalid(self):
        with self.assertRaises(ValueError):export_attempt_history_trend(snapshot([]),snapshot([]),min_matched_run_coverage=2)

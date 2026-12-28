import json,unittest
from video_engine.story_quality_compare_cli import compact_cue_review
class OtherMetricTests(unittest.TestCase):
    def test_non_cue_failure_visible(self):
        r=compact_cue_review({"status":"fail","drift_status":"fail","actionable_drift":[{"scope":"timing","metric":"start_offset_ms","absolute_delta":12,"maximum":5,"status":"fail","text":"private"}]}, {"sample_rate":16000,"cues":[]})
        self.assertEqual(r["actionable_cue_metrics"],[])
        self.assertEqual(r["actionable_other_metrics"][0]["metric"],"start_offset_ms")
        self.assertNotIn("private",json.dumps(r))

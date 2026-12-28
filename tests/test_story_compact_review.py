import json,unittest
from video_engine.story_quality_compare_cli import compact_cue_review
class CompactReviewTests(unittest.TestCase):
    def test_review(self):
        cue=dict(index=2,start_sample=8000,end_sample=16000,text="private")
        result=dict(status="fail",drift_status="fail",actionable_drift=[
            dict(scope="cue:2",metric="rms_dbfs",absolute_delta=2,maximum=1,status="fail",text="private"),
            dict(scope="timing",metric="x",absolute_delta=2,maximum=1,status="fail")])
        r=compact_cue_review(result,dict(sample_rate=16000,cues=[cue]))
        self.assertEqual(len(r["actionable_cue_metrics"]),1)
        self.assertEqual(r["actionable_cue_metrics"][0]["start_seconds"],.5)
        self.assertNotIn("private",json.dumps(r))
        with self.assertRaises(ValueError):compact_cue_review(result,dict(sample_rate=16000,cues=[]))

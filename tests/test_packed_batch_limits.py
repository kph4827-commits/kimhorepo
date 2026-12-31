import tempfile,unittest
from video_engine.render_job_cache import materialize_scene_jobs
class PackedBatchLimitTests(unittest.TestCase):
    def test_oversized_rejected_before_expansion(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):materialize_scene_jobs(d,"1",{"format":"packed_scene_jobs_v1","jobs":[{}]*33},{})

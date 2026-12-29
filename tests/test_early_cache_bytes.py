import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from video_engine.render_job_cache import inspect_scene_jobs_cache,materialize_scene_job,verify_stage_artifact
class EarlyCacheBytes(unittest.TestCase):
    def test_budget_before_hash_and_unique_missing(self):
        jobs=[dict(start_frame=i,end_frame_exclusive=i+2,frames=2,fps=24) for i in (0,2)]
        motion=dict(schema_version=1,fps=24,poses=[{"i":i} for i in range(4)])
        def render(**kw):kw["output_path"].write_bytes(b"12345");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"cache"
            self.assertEqual(inspect_scene_jobs_cache(root,"1",[jobs[0]]*2,motion,max_unique_missing_jobs=1)["misses"],2)
            with self.assertRaisesRegex(ValueError,"Unique missing"):inspect_scene_jobs_cache(root,"1",jobs,motion,max_unique_missing_jobs=1)
            for job in jobs:materialize_scene_job(root,"1",job,motion,renderer=render)
            with patch("video_engine.render_job_cache.verify_stage_artifact",wraps=verify_stage_artifact) as verify:
                with self.assertRaisesRegex(ValueError,"Total cached byte"):inspect_scene_jobs_cache(root,"1",jobs,motion,max_cached_bytes=9)
                self.assertEqual(verify.call_count,1)
            self.assertEqual(inspect_scene_jobs_cache(root,"1",jobs,motion,max_cached_bytes=10)["hits"],2)

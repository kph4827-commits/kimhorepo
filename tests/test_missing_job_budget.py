import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from video_engine.render_job_cache import inspect_scene_jobs_cache,stage_cache_key,materialize_scene_job
class MissingJobBudget(unittest.TestCase):
    def test_early_missing_gate(self):
        jobs=[dict(start_frame=i,end_frame_exclusive=i+2,frames=2,fps=24) for i in (0,2,4)]
        motion=dict(schema_version=1,fps=24,poses=[{"i":i} for i in range(6)])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"cache"
            with patch("video_engine.render_job_cache.stage_cache_key",wraps=stage_cache_key) as key:
                with self.assertRaisesRegex(ValueError,"Missing job budget"):inspect_scene_jobs_cache(root,"1",jobs,motion,max_missing_jobs=0)
                self.assertEqual(key.call_count,1)
            self.assertFalse(root.exists())
            def renderer(**kw):kw["output_path"].write_bytes(b"123");return {"status":"pass"}
            materialize_scene_job(root,"1",jobs[0],motion,renderer=renderer)
            self.assertEqual(inspect_scene_jobs_cache(root,"1",jobs,motion,max_missing_jobs=2)["missing_job_indices"],[1,2])

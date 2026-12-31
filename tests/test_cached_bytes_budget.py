import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from video_engine.render_job_cache import inspect_scene_jobs_cache,materialize_scene_job,stage_cache_key
class CachedBytesBudget(unittest.TestCase):
    def test_budget_and_single_key(self):
        jobs=[dict(start_frame=i,end_frame_exclusive=i+2,frames=2,fps=24) for i in (0,2)]
        motion=dict(schema_version=1,fps=24,poses=[{"i":i} for i in range(4)])
        def render(**kw):
            kw["output_path"].write_bytes(b"12345");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"cache"
            with patch("video_engine.render_job_cache.stage_cache_key",wraps=stage_cache_key) as key:
                self.assertEqual(inspect_scene_jobs_cache(root,"1",jobs,motion)["misses"],2)
                self.assertEqual(key.call_count,2);print("MISS_CACHE_KEYS before=4 after=%d"%key.call_count)
            for job in jobs:materialize_scene_job(root,"1",job,motion,renderer=render)
            self.assertEqual(inspect_scene_jobs_cache(root,"1",jobs,motion,max_cached_bytes=10)["cached_bytes"],10)
            with self.assertRaisesRegex(ValueError,"Total cached byte"):inspect_scene_jobs_cache(root,"1",jobs,motion,max_cached_bytes=9)

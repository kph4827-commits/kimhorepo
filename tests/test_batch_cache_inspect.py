import tempfile,unittest
from pathlib import Path
from video_engine.render_job_cache import inspect_scene_jobs_cache,materialize_scene_job
class BatchCacheInspect(unittest.TestCase):
    def test_coverage(self):
        jobs=[dict(start_frame=i,end_frame_exclusive=i+2,frames=2,fps=24) for i in (0,2)]
        motion=dict(schema_version=1,fps=24,poses=[{"i":i} for i in range(4)])
        def render(**kw):
            kw["output_path"].write_bytes(b"12345");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"cache"
            self.assertEqual(inspect_scene_jobs_cache(root,"1",jobs,motion)["misses"],2);self.assertFalse(root.exists())
            materialize_scene_job(root,"1",jobs[0],motion,renderer=render)
            self.assertEqual(inspect_scene_jobs_cache(root,"1",jobs,motion),dict(jobs=2,hits=1,misses=1,missing_job_indices=[1],cached_bytes=5))
            with self.assertRaises(ValueError):inspect_scene_jobs_cache(root,"1",jobs,motion,max_jobs=1)

import tempfile,unittest
from pathlib import Path
from video_engine.render_job_cache import inspect_scene_jobs_cache,iter_materialize_scene_jobs
class SharedBatchPreflight(unittest.TestCase):
    def test_common_budget(self):
        jobs=[dict(start_frame=i,end_frame_exclusive=i+2,frames=2,fps=24) for i in (0,2)]
        motion=dict(schema_version=1,fps=24,poses=[{"i":i} for i in range(4)])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"cache"
            with self.assertRaisesRegex(ValueError,"Total frame budget exceeded"):inspect_scene_jobs_cache(root,"1",jobs,motion,max_total_frames=3)
            with self.assertRaisesRegex(ValueError,"Total frame budget exceeded"):next(iter_materialize_scene_jobs(root,"1",jobs,motion,max_total_frames=3))
            self.assertFalse(root.exists());self.assertEqual(inspect_scene_jobs_cache(root,"1",jobs,motion,max_total_frames=4)["misses"],2)

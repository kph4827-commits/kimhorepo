import tempfile,unittest
from pathlib import Path
from video_engine.render_job_cache import inspect_scene_cache,materialize_scene_job
class InspectSceneCache(unittest.TestCase):
    def test_readonly_hit_miss_and_corruption(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);motion=dict(schema_version=1,fps=24,poses=[{},{}])
        def render(**kw):
            kw["output_path"].write_bytes(b"12345");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"cache"
            miss=inspect_scene_cache(root,"1",job,motion)
            self.assertFalse(miss["cache_hit"]);self.assertFalse(root.exists())
            r=materialize_scene_job(root,"1",job,motion,renderer=render)
            hit=inspect_scene_cache(root,"1",job,motion)
            self.assertTrue(hit["cache_hit"]);self.assertEqual((hit["cache_key"],hit["bytes"]),(miss["cache_key"],5))
            r["path"].write_bytes(b"abcde")
            with self.assertRaises(ValueError):inspect_scene_cache(root,"1",job,motion)

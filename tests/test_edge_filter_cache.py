import tempfile,unittest
from video_engine.render_job_cache import materialize_scene_job
class EdgeFilterCache(unittest.TestCase):
    def test_cache_policy(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);motion=dict(schema_version=1,fps=24,poses=[{},{}]);calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            a=materialize_scene_job(d,"1",job,motion,renderer=render,denoise=True)
            b=materialize_scene_job(d,"1",job,motion,renderer=render,denoise=True,denoise_edge_threshold=32)
            c=materialize_scene_job(d,"1",job,motion,cache_only=True,denoise=True,denoise_edge_threshold=32)
            self.assertTrue(c["cache_hit"]);self.assertNotEqual(a["path"],b["path"])
            self.assertEqual(len(calls),2);self.assertEqual(calls[1]["denoise_edge_threshold"],32)
            with self.assertRaises(ValueError):materialize_scene_job(d,"1",job,motion,renderer=render,denoise_edge_threshold=32)

import tempfile,unittest
from video_engine.render_job_cache import materialize_scene_job
class DenoiseCachePolicy(unittest.TestCase):
    def test_opt_in_identity_default_preserved(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);motion=dict(schema_version=1,fps=24,poses=[{},{}]);calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            a=materialize_scene_job(d,"1",job,motion,renderer=render)
            b=materialize_scene_job(d,"1",job,motion,renderer=render,denoise=False)
            c=materialize_scene_job(d,"1",job,motion,renderer=render,denoise=True)
            self.assertTrue(b["cache_hit"]);self.assertNotEqual(a["path"],c["path"])
            self.assertEqual(len(calls),2);self.assertNotIn("denoise",calls[0]);self.assertTrue(calls[1]["denoise"])

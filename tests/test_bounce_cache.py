import tempfile,unittest
from video_engine.render_job_cache import materialize_scene_job
class BounceCache(unittest.TestCase):
    def test_separate_cache(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);motion=dict(schema_version=1,fps=24,poses=[{},{}]);calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            a=materialize_scene_job(d,"1",job,motion,renderer=render)
            b=materialize_scene_job(d,"1",job,motion,renderer=render,max_bounces=2)
            c=materialize_scene_job(d,"1",job,motion,cache_only=True,max_bounces=2)
            self.assertTrue(c["cache_hit"]);self.assertNotEqual(a["path"],b["path"])
            self.assertEqual(len(calls),2);self.assertEqual(calls[1]["max_bounces"],2)
            with self.assertRaises(ValueError):materialize_scene_job(d,"1",job,motion,renderer=render,max_bounces=True)

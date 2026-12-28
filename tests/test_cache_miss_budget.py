import tempfile,unittest
from video_engine.render_job_cache import iter_materialize_scene_jobs
class CacheMissBudget(unittest.TestCase):
    def test_miss_count_and_resume(self):
        jobs=[dict(start_frame=i,end_frame_exclusive=i+2,frames=2,fps=24) for i in (0,2)]
        motion=dict(schema_version=1,fps=24,poses=[{"i":i} for i in range(4)]);calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"12345");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            it=iter_materialize_scene_jobs(d,"1",jobs,motion,renderer=render,max_cache_misses=1)
            next(it)
            with self.assertRaisesRegex(ValueError,"miss budget exhausted"):next(it)
            self.assertEqual(len(calls),1)
            out=list(iter_materialize_scene_jobs(d,"1",jobs,motion,renderer=render,max_cache_misses=1))
            self.assertTrue(out[0]["cache_hit"]);self.assertFalse(out[1]["cache_hit"])
            self.assertTrue(all(x["cache_hit"] for x in iter_materialize_scene_jobs(d,"1",jobs,motion,max_cache_misses=0)))
            self.assertEqual(len(calls),2)

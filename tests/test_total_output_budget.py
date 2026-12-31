import tempfile,unittest
from video_engine.render_job_cache import iter_materialize_scene_jobs
class TotalOutputBudget(unittest.TestCase):
    def test_limit_and_resume(self):
        jobs=[dict(start_frame=i,end_frame_exclusive=i+2,frames=2,fps=24) for i in (0,2)]
        motion=dict(schema_version=1,fps=24,poses=[{"i":i} for i in range(4)]);calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"12345");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            it=iter_materialize_scene_jobs(d,"1",jobs,motion,renderer=render,max_total_output_bytes=5)
            next(it)
            with self.assertRaisesRegex(ValueError,"budget exhausted"):next(it)
            self.assertEqual(len(calls),1)
            out=list(iter_materialize_scene_jobs(d,"1",jobs,motion,renderer=render,max_total_output_bytes=10))
            self.assertTrue(out[0]["cache_hit"]);self.assertFalse(out[1]["cache_hit"]);self.assertEqual(len(calls),2)
            with self.assertRaisesRegex(ValueError,"budget exceeded"):list(iter_materialize_scene_jobs(d,"1",jobs,motion,cache_only=True,max_total_output_bytes=9))

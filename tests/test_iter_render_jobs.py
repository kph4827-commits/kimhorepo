import tempfile,unittest
from video_engine.render_job_cache import iter_materialize_scene_jobs,materialize_scene_jobs
class IncrementalRenderJobs(unittest.TestCase):
    def test_incremental_yield_and_cache_resume(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);job2=dict(start_frame=2,end_frame_exclusive=4,frames=2,fps=24)
        motion=dict(schema_version=1,fps=24,poses=[0,1,2,3]);calls=[]
        def render(**kw):calls.append(kw);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            g=iter_materialize_scene_jobs(d,"1",[job,job2],motion,renderer=render,max_rendered_frames=2)
            self.assertEqual(calls,[]);first=next(g);self.assertEqual(len(calls),1);g.close()
            r=materialize_scene_jobs(d,"1",[job,job2],motion,renderer=render,max_rendered_frames=2)
            self.assertEqual([x["cache_hit"] for x in r],[True,False]);self.assertEqual(len(calls),2)
            self.assertEqual(calls[1]["max_rendered_frames"],2)

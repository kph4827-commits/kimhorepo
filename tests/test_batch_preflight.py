import tempfile,unittest
from video_engine.render_job_cache import materialize_scene_jobs
class BatchPreflightTests(unittest.TestCase):
    def test_invalid_late_job_no_render(self):
        job={"start_frame":0,"end_frame_exclusive":2,"frames":2,"fps":24}
        motion={"schema_version":1,"fps":24,"poses":[0,1]}
        calls=[]
        def render(**kw):calls.append(1);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):materialize_scene_jobs(d,"1",[job,{**job,"end_frame_exclusive":4}],motion,renderer=render)
            self.assertEqual(calls,[])

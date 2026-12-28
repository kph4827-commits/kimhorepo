import tempfile,unittest
from video_engine.render_job_cache import materialize_scene_job
class SceneJobCacheTests(unittest.TestCase):
    def test_slice_and_hit(self):
        job={"start_frame":2,"end_frame_exclusive":4,"frames":2,"fps":24,"camera":"wide"}
        motion={"schema_version":1,"fps":24,"poses":[0,1,2,3],"secondary_poses":[4,5,6,7]}
        calls=[]
        def renderer(**kw):calls.append(kw);kw["output_path"].write_bytes(b"ok");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            a=materialize_scene_job(d,"1",job,motion,renderer=renderer)
            b=materialize_scene_job(d,"1",job,motion,renderer=renderer)
            self.assertFalse(a["cache_hit"]);self.assertTrue(b["cache_hit"]);self.assertEqual(len(calls),1)
            self.assertEqual(calls[0]["motion"]["poses"],[2,3]);self.assertEqual(calls[0]["motion"]["secondary_poses"],[6,7])
            with self.assertRaises(ValueError):materialize_scene_job(d,"1",{**job,"end_frame_exclusive":5},motion,renderer=renderer)

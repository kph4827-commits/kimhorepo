import unittest,tempfile
from video_engine.render_job_cache import materialize_scene_job
class CacheMotionGate(unittest.TestCase):
    def test_default_key_preserved_and_stricter_gate_separate(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);motion=dict(schema_version=1,fps=24,poses=[{},{}])
        calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            a=materialize_scene_job(d,"1",job,motion,renderer=render)
            b=materialize_scene_job(d,"1",job,motion,renderer=render,min_motion_change=.001)
            c=materialize_scene_job(d,"1",job,motion,renderer=render,min_motion_change=.005)
            self.assertTrue(b["cache_hit"]);self.assertNotEqual(a["path"],c["path"])
            self.assertNotIn("min_motion_change",calls[0]);self.assertEqual(calls[1]["min_motion_change"],.005)
            with self.assertRaises(ValueError):materialize_scene_job(d,"1",job,motion,renderer=render,min_motion_change=-1)

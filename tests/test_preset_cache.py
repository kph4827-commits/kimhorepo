import tempfile,unittest
from video_engine.render_job_cache import materialize_scene_job
class PresetCache(unittest.TestCase):
    def test_cache_identity(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);motion=dict(schema_version=1,fps=24,poses=[{},{}]);calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            a=materialize_scene_job(d,"1",job,motion,renderer=render)
            b=materialize_scene_job(d,"1",job,motion,renderer=render,encode_preset="veryfast")
            hit=materialize_scene_job(d,"1",job,motion,cache_only=True,encode_preset="veryfast")
            self.assertTrue(hit["cache_hit"]);self.assertNotEqual(a["path"],b["path"])
            self.assertEqual(len(calls),2);self.assertEqual(calls[1]["encode_preset"],"veryfast")
            with self.assertRaises(ValueError):materialize_scene_job(d,"1",job,motion,renderer=render,encode_preset="invalid")

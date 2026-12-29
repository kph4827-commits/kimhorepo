import unittest,tempfile
from pathlib import Path
from video_engine.render_job_cache import materialize_scene_job,inspect_scene_cache
class ResourceCache(unittest.TestCase):
    def test_defaults_and_resource_identity(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);motion=dict(schema_version=1,fps=24,poses=[{"i":0},{"i":1}])
        calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"cache";a=materialize_scene_job(root,"1",job,motion,renderer=render)
            b=materialize_scene_job(root,"1",job,motion,renderer=render,render_threads=2,encode_threads=2,png_cache_frames=2)
            self.assertTrue(b["cache_hit"]);self.assertEqual(a["path"],b["path"])
            self.assertFalse(inspect_scene_cache(root,"1",job,motion,render_threads=1)["cache_hit"])
            c=materialize_scene_job(root,"1",job,motion,renderer=render,render_threads=1,encode_threads=1,png_cache_frames=3)
            self.assertFalse(c["cache_hit"]);self.assertEqual(len(calls),2);self.assertEqual(calls[-1]["png_cache_frames"],3)
            with self.assertRaises(ValueError):inspect_scene_cache(root,"1",job,motion,png_cache_frames=9)

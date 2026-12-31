import tempfile,unittest
from pathlib import Path
from video_engine.render_job_cache import materialize_scene_job,materialize_scene_jobs
class CacheOnlyMode(unittest.TestCase):
    def test_cache_only_miss_does_not_create_or_render(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);motion=dict(schema_version=1,fps=24,poses=[{},{}])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"cache";calls=[]
            def render(**kw):
                calls.append(1);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
            with self.assertRaises(FileNotFoundError):materialize_scene_job(root,"1",job,motion,cache_only=True,renderer=render)
            self.assertFalse(root.exists());self.assertEqual(calls,[])
            first=materialize_scene_job(root,"1",job,motion,renderer=render)
            hit=materialize_scene_jobs(root,"1",[job],motion,cache_only=True)
            self.assertEqual(hit[0]["path"],first["path"]);self.assertEqual(calls,[1])
            first["path"].write_bytes(b"bad!")
            with self.assertRaises(ValueError):materialize_scene_job(root,"1",job,motion,cache_only=True)

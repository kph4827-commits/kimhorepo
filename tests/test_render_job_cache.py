import tempfile,unittest
from pathlib import Path
from video_engine.render_job_cache import materialize_render_job
class JobCacheTests(unittest.TestCase):
    def test_hit_and_corruption(self):
        calls=[]
        def render(p):calls.append(p);p.write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            a=materialize_render_job(d,"1",{"frames":2},render)
            b=materialize_render_job(d,"1",{"frames":2},render)
            self.assertFalse(a["cache_hit"]);self.assertTrue(b["cache_hit"]);self.assertEqual(len(calls),1)
            b["path"].write_bytes(b"changed")
            with self.assertRaises(ValueError):materialize_render_job(d,"1",{"frames":2},render)
    def test_failed_render_no_publication(self):
        with tempfile.TemporaryDirectory() as d:
            def render(p):p.write_bytes(b"partial");return {"status":"fail"}
            with self.assertRaises(ValueError):materialize_render_job(d,"1",{},render)
            self.assertEqual(list(Path(d).iterdir()),[])

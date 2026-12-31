import unittest,tempfile
from unittest.mock import patch
from video_engine import render_job_cache as c
class CacheKeyReuse(unittest.TestCase):
    def test_hit_key_once(self):
        def render(p):p.write_bytes(b"test");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            c.materialize_render_job(d,"1",{},render)
            with patch.object(c,"stage_cache_key",wraps=c.stage_cache_key) as key,patch("video_engine.stage_artifact.stage_cache_key",side_effect=AssertionError("duplicate key")):
                hit=c.materialize_render_job(d,"1",{},render)
            self.assertTrue(hit["cache_hit"]);self.assertEqual(key.call_count,1)
    def test_mutation_rejected(self):
        inputs={"a":1}
        def render(p):p.write_bytes(b"test");inputs["a"]=2;return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"inputs changed"):c.materialize_render_job(d,"1",inputs,render)

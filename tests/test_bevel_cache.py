import tempfile,unittest
from video_engine.render_job_cache import materialize_scene_job,inspect_scene_cache
class BevelCacheTests(unittest.TestCase):
    def test_visual_identity_default_and_changed(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24)
        motion=dict(schema_version=1,fps=24,poses=[{},{}]);calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(materialize_scene_job(d,"v",job,motion,renderer=render)["cache_hit"])
            self.assertTrue(materialize_scene_job(d,"v",job,motion,renderer=render,edge_bevel=0)["cache_hit"])
            self.assertFalse(inspect_scene_cache(d,"v",job,motion,edge_bevel=.05)["cache_hit"])
            self.assertFalse(materialize_scene_job(d,"v",job,motion,renderer=render,edge_bevel=.05)["cache_hit"])
            self.assertTrue(materialize_scene_job(d,"v",job,motion,renderer=render,edge_bevel=.05)["cache_hit"])
            self.assertEqual(len(calls),2);self.assertEqual(calls[1]["edge_bevel"],.05)
            for v in (True,-.01,.11,float("inf")):
                with self.assertRaisesRegex(ValueError,"Invalid edge bevel"):inspect_scene_cache(d,"v",job,motion,edge_bevel=v)

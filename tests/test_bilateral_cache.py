import unittest,tempfile
from video_engine.render_job_cache import materialize_scene_job,inspect_scene_cache
class BilateralCacheTests(unittest.TestCase):
    def test_visual_identity_and_invalid_double_filter(self):
        j=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24)
        m=dict(schema_version=1,fps=24,poses=[{},{}]);calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(materialize_scene_job(d,"v",j,m,renderer=render)["cache_hit"])
            self.assertTrue(materialize_scene_job(d,"v",j,m,renderer=render,bilateral_sigma=None)["cache_hit"])
            self.assertFalse(inspect_scene_cache(d,"v",j,m,bilateral_sigma=35)["cache_hit"])
            self.assertFalse(materialize_scene_job(d,"v",j,m,renderer=render,bilateral_sigma=35)["cache_hit"])
            self.assertTrue(materialize_scene_job(d,"v",j,m,renderer=render,bilateral_sigma=35.)["cache_hit"])
            self.assertFalse(inspect_scene_cache(d,"v",j,m,bilateral_sigma=25)["cache_hit"])
            with self.assertRaisesRegex(ValueError,"Invalid bilateral denoise"):inspect_scene_cache(d,"v",j,m,bilateral_sigma=35,denoise=True)
            self.assertEqual(len(calls),2);self.assertEqual(calls[1]["bilateral_sigma"],35.)

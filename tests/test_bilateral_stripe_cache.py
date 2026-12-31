import tempfile,unittest
from video_engine.render_job_cache import materialize_scene_job,inspect_scene_cache
class StripeCache(unittest.TestCase):
    def test_resource_only_setting_and_preflight(self):
        j=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24)
        m=dict(schema_version=1,fps=24,poses=[{},{}]);calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(materialize_scene_job(d,"v",j,m,renderer=render,bilateral_sigma=35,bilateral_stripe_rows=16)["cache_hit"])
            self.assertTrue(materialize_scene_job(d,"v",j,m,renderer=render,bilateral_sigma=35,bilateral_stripe_rows=64)["cache_hit"])
            for v in (0,True,257):
                with self.assertRaisesRegex(ValueError,"stripe size"):inspect_scene_cache(d,"v",j,m,bilateral_sigma=35,bilateral_stripe_rows=v)
            self.assertEqual(len(calls),1);self.assertEqual(calls[0]["bilateral_stripe_rows"],16)

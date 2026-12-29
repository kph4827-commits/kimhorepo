import tempfile,unittest
from video_engine.render_job_cache import materialize_scene_job
class PreviewResourceCache(unittest.TestCase):
    def test_guard_cache_reuse(self):
        j=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24)
        m=dict(schema_version=1,fps=24,poses=[{},{}])
        settings=dict(resolution=(64,64),samples=1,png_cache_frames=4,max_png_cache_bytes=24576,max_raw_rgb_bytes=24576,max_pixel_samples=8192)
        calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(materialize_scene_job(d,"v",j,m,renderer=render,**settings)["cache_hit"])
            self.assertTrue(materialize_scene_job(d,"v",j,m,renderer=render,**{**settings,"max_pixel_samples":9000})["cache_hit"])
            with self.assertRaisesRegex(ValueError,"Pixel sample budget exceeded"):materialize_scene_job(d,"v",j,m,renderer=render,**{**settings,"max_pixel_samples":8191})
            self.assertEqual(len(calls),1);self.assertEqual(calls[0].get("png_cache_frames",2),2)

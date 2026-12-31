import unittest,tempfile
from video_engine.render_job_cache import materialize_scene_job,materialize_scene_jobs,inspect_scene_cache
class HDCacheGuard(unittest.TestCase):
    def test_high_resolution_and_frame_limits_on_hit(self):
        a={"shoulder":[.6,0,1.65],"elbow":[.7,0,1.15],"hand":[1.,0,.9]}
        b=dict(a,hand=[.5,0,.9])
        m=dict(schema_version=1,fps=24,poses=[a,b,a,b])
        j=dict(start_frame=0,end_frame_exclusive=4,frames=4,fps=24)
        opts=dict(resolution=(1920,1080),samples=1,reuse_static_frames=True,reuse_repeated_frames=True,max_raw_rgb_bytes=24883200,max_pixel_samples=8294400)
        calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(materialize_scene_jobs(d,"v",[j],m,renderer=render,max_total_pixel_samples=8294400,max_rendered_frames=2,**opts)[0]["cache_hit"])
            self.assertTrue(materialize_scene_job(d,"v",j,m,renderer=render,max_rendered_frames=3,**opts)["cache_hit"])
            with self.assertRaisesRegex(ValueError,"Rendered frame limit exceeded"):inspect_scene_cache(d,"v",j,m,max_rendered_frames=1,**opts)
            with self.assertRaisesRegex(ValueError,"High-resolution preview requires"):inspect_scene_cache(d,"v",j,m,**{k:v for k,v in opts.items() if k!="max_raw_rgb_bytes"})
            self.assertEqual(len(calls),1)

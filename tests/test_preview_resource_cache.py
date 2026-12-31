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

    def test_packed_overbudget_rejects_without_unpacking(self):
        from unittest.mock import patch
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24)
        motion=dict(schema_version=1,format="packed_pose_v1",fps=24,pose_rows=[[0]*9+[False]]*1000)
        with tempfile.TemporaryDirectory() as d,patch("video_engine.arm_ik3d.unpack_render_motion_windows",side_effect=AssertionError("unpacked before budget")):
            with self.assertRaisesRegex(ValueError,"Pixel sample budget exceeded"):
                materialize_scene_job(d,"v",job,motion,resolution=(64,64),samples=1,max_pixel_samples=8191)

    def test_style_identity_and_rendered_budget_on_hits(self):
        from video_engine.render_job_cache import inspect_scene_cache
        a=dict(shoulder=[.6,0,1.65],elbow=[.7,0,1.15],hand=[1.,0,.9])
        b=dict(a,hand=[.5,0,.9])
        m=dict(schema_version=1,fps=24,poses=[a,b,a,b])
        j=dict(start_frame=0,end_frame_exclusive=4,frames=4,fps=24)
        settings=dict(resolution=(64,64),samples=1,reuse_static_frames=True,reuse_repeated_frames=True)
        calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(materialize_scene_job(d,"v",j,m,renderer=render,**settings,surface_style="metallic",max_rendered_pixel_samples=8192)["cache_hit"])
            self.assertTrue(materialize_scene_job(d,"v",j,m,renderer=render,**settings,surface_style="metallic",max_rendered_pixel_samples=9000)["cache_hit"])
            self.assertFalse(inspect_scene_cache(d,"v",j,m,**settings,surface_style="matte_ceramic")["cache_hit"])
            with self.assertRaisesRegex(ValueError,"Rendered pixel sample budget exceeded"):
                inspect_scene_cache(d,"v",j,m,**settings,surface_style="metallic",max_rendered_pixel_samples=8191)
            self.assertEqual(len(calls),1)
            self.assertEqual((calls[0]["surface_style"],calls[0]["max_rendered_pixel_samples"]),("metallic",8192))

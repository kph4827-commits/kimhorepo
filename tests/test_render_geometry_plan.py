import unittest
from unittest.mock import patch
from video_engine.blender_smoke import plan_render_geometry
class RenderGeometryPlan(unittest.TestCase):
    def test_no_blender_and_repeat_policy(self):
        a=dict(shoulder=[.6,0,1.65],elbow=[.7,0,1.15],hand=[1.,0,.9])
        b=dict(a,hand=[.5,0,.9])
        m=dict(schema_version=1,fps=24,poses=[a,b,a,a])
        with patch("shutil.which",side_effect=AssertionError("unneeded process")):
            self.assertEqual(plan_render_geometry(frames=4,motion=m,reuse_static_frames=True)["planned_rendered_frames"],3)
            r=plan_render_geometry(frames=4,motion=m,reuse_static_frames=True,reuse_repeated_frames=True)
        self.assertEqual((r["planned_rendered_frames"],r["validated_motion_geometries"]),(2,2))
        with self.assertRaises(ValueError):plan_render_geometry(frames=4,motion=m,reuse_repeated_frames=True)

    def test_render_only_pixel_budget_observes_reuse(self):
        from video_engine.blender_smoke import render_blender_motion_smoke
        a=dict(shoulder=[.6,0,1.65],elbow=[.7,0,1.15],hand=[1.,0,.9])
        b=dict(a,hand=[.5,0,.9])
        m=dict(schema_version=1,fps=24,poses=[a,b,a,b])
        kw=dict(frames=4,motion=m,resolution=(64,64),samples=1,reuse_static_frames=True,reuse_repeated_frames=True)
        with patch("shutil.which",side_effect=AssertionError("renderer queried")):
            with self.assertRaisesRegex(ValueError,"Rendered pixel sample budget exceeded"):
                render_blender_motion_smoke(**kw,max_rendered_pixel_samples=8191)
            with self.assertRaisesRegex(ValueError,"Rendered pixel sample budget exceeded"):
                render_blender_motion_smoke(**{**kw,"reuse_repeated_frames":False},max_rendered_pixel_samples=8192)
        with patch("shutil.which",return_value=None) as which:
            self.assertEqual(render_blender_motion_smoke(**kw,max_rendered_pixel_samples=8192)["status"],"unavailable")
            which.assert_called_once()

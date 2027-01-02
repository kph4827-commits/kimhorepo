import unittest,shutil
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke
class StudioRenderBudget(unittest.TestCase):
    def test_budget_rejects_before_blender(self):
        with patch("video_engine.blender_smoke.shutil.which",side_effect=AssertionError("must reject before invoking Blender")):
            with self.assertRaisesRegex(ValueError,"limit exceeded"):render_blender_motion_smoke(frames=3,max_rendered_frames=2)
    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_studio_light_and_exact_reuse_limit(self):
        p={"shoulder":[.6,0,1.65],"elbow":[.7,0,1.15],"hand":[1.,0,.9]}
        q=dict(p,hand=[.9,0,1.55])
        m=dict(schema_version=1,fps=24,poses=[p,p,q])
        r=render_blender_motion_smoke(frames=3,motion=m,resolution=(64,64),samples=1,lighting="studio",reuse_static_frames=True,max_rendered_frames=2)
        self.assertEqual((r["lighting"],r["rendered_frames"],r["reused_frames"]),("studio",2,1))

import unittest,shutil
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke
class OrbitBudget(unittest.TestCase):
    def test_early_guards(self):
        with patch("shutil.which",side_effect=AssertionError("unnecessary render")):
            with self.assertRaisesRegex(ValueError,"cache byte budget"):render_blender_motion_smoke(resolution=(64,64),max_png_cache_bytes=1)
            with self.assertRaisesRegex(ValueError,"Orbit camera"):render_blender_motion_smoke(camera="orbit",motion={},reuse_static_frames=True)
    @unittest.skipUnless(shutil.which("blender"),"Blender absent")
    def test_orbit(self):
        r=render_blender_motion_smoke(frames=2,resolution=(64,64),samples=1,camera="orbit",png_cache_frames=4,max_png_cache_bytes=64*64*3*2)
        self.assertEqual((r["camera"],r["png_cache_frames"],r["rendered_frames"]),("orbit",2,2));self.assertGreater(r["mean_frame_change"],0)

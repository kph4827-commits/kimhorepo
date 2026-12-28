import shutil,unittest
from video_engine.blender_smoke import render_blender_motion_smoke
class MotionSmokeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"),"Blender unavailable")
    def test_actual_motion(self):
        r=render_blender_motion_smoke()
        self.assertEqual(r["status"],"pass");self.assertEqual(r["frames"],4)
        self.assertGreater(r["minimum_frame_change"],.001)
        print("MOTION_3D",r)
    def test_invalid_bounds(self):
        with self.assertRaises(ValueError):render_blender_motion_smoke(frames=1)

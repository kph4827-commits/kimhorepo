import shutil,unittest
from video_engine.blender_smoke import render_blender_motion_smoke
class LowAngleRender(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_actual_low_angle(self):
        r=render_blender_motion_smoke(frames=2,resolution=(64,64),samples=1,camera="low_angle",lighting="dramatic")
        self.assertEqual((r["status"],r["camera"],r["rendered_frames"]),("pass","low_angle",2))
        self.assertGreater(r["minimum_frame_change"],0)

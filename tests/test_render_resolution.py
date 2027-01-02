import shutil,unittest
from video_engine.blender_smoke import render_blender_motion_smoke
class RenderResolutionTests(unittest.TestCase):
    def test_invalid(self):
        for size in ((95,96),(800,600),(64,)):
            with self.assertRaises(ValueError):render_blender_motion_smoke(resolution=size)
        with self.assertRaises(ValueError):render_blender_motion_smoke(samples=0)
    @unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
    def test_rectangular_output(self):
        r=render_blender_motion_smoke(frames=2,encode=True,resolution=(160,96),samples=3)
        self.assertEqual(r["resolution"],[160,96])
        self.assertEqual(r["samples"],3)

import unittest,shutil
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke
class OrbitSweep(unittest.TestCase):
    def test_invalid_sweeps(self):
        with patch("shutil.which",side_effect=AssertionError("render started")):
            for value in (0,181,float("nan"),True):
                with self.assertRaisesRegex(ValueError,"orbit sweep"):
                    render_blender_motion_smoke(camera="orbit",orbit_degrees=value)
            with self.assertRaisesRegex(ValueError,"orbit sweep"):
                render_blender_motion_smoke(orbit_degrees=90)
    @unittest.skipUnless(shutil.which("blender"),"Blender absent")
    def test_reverse_sweep(self):
        r=render_blender_motion_smoke(frames=2,resolution=(64,64),samples=1,camera="orbit",orbit_degrees=-90)
        self.assertEqual(r["orbit_degrees"],-90)
        self.assertEqual(r["rendered_frames"],2)
        self.assertGreater(r["mean_frame_change"],0)

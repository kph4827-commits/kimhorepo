import unittest,shutil
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke,plan_render_geometry
class RenderThreads(unittest.TestCase):
    def test_preflight(self):
        with patch("shutil.which",side_effect=AssertionError("unnecessary lookup")):
            for kw in (dict(render_threads=0),dict(encode_threads=True)):
                with self.assertRaisesRegex(ValueError,"thread count"):render_blender_motion_smoke(**kw)
    @unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"tools unavailable")
    def test_single_thread_render(self):
        r=render_blender_motion_smoke(frames=2,resolution=(64,64),samples=1,render_threads=1,encode_threads=1,encode=True)
        self.assertEqual(r["render_threads"],1);self.assertEqual(r["encoded"]["threads"],1)

import unittest,shutil
from video_engine.blender_smoke import render_blender_motion_smoke
class EncodePreset(unittest.TestCase):
    def test_invalid(self):
        for kw in (dict(encode_preset="fast"),dict(encode=True,encode_preset="invalid")):
            with self.assertRaisesRegex(ValueError,"preset"):render_blender_motion_smoke(**kw)
    @unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"tools unavailable")
    def test_encode(self):
        r=render_blender_motion_smoke(frames=2,resolution=(64,64),samples=1,encode=True,crf=28,encode_preset="veryfast")
        self.assertEqual((r["encoded"]["preset"],r["encoded"]["frames"]),("veryfast",2))

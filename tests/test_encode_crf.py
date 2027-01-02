import unittest,shutil
from unittest.mock import patch
from pathlib import Path
from video_engine.blender_smoke import _median_denoise_frames,render_blender_motion_smoke
class EncodeCRF(unittest.TestCase):
    def test_validation_and_zero_filter(self):
        with patch("PIL.Image.open",side_effect=AssertionError("unnecessary decode")):
            self.assertEqual(_median_denoise_frames(Path("unused"),4,0),0)
        for kwargs in (dict(crf=20),dict(crf=True,encode=True),dict(crf=52,encode=True)):
            with self.assertRaisesRegex(ValueError,"CRF"):render_blender_motion_smoke(**kwargs)
    @unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"tools unavailable")
    def test_real_encode(self):
        r=render_blender_motion_smoke(frames=2,resolution=(64,64),samples=1,encode=True,crf=28,denoise=True,denoise_edge_threshold=0)
        self.assertEqual((r["encoded"]["crf"],r["encoded"]["frames"],r["denoised_unique_frames"]),(28,2,0))

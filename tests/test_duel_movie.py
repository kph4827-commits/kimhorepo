import unittest,tempfile,shutil
from pathlib import Path
from unittest.mock import patch
from video_engine.render_profile import RenderProfile
from video_engine.duel_movie import make_duel
from scripts.verify_mp4 import verify

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class DuelMovieTests(unittest.TestCase):
    def test_export(self):
        with tempfile.TemporaryDirectory() as d, patch("video_engine.duel_movie.profile",return_value=RenderProfile(160,90,4,2,1)):
            p=Path(d)/"duel.mp4"
            self.assertEqual(make_duel(p,1),4)
            self.assertEqual(verify(p)["width"],160)

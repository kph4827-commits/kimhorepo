import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine.impact_vfx import duel_impact_events,impact_overlay
from video_engine.duel_movie import make_duel
from video_engine.render_profile import RenderProfile
from video_engine.anime_duel import duel_frame

class DuelVFXIntegrationTests(unittest.TestCase):
    def test_scaled_track(self):
        a=duel_impact_events(5,320,180,12)
        b=duel_impact_events(5,640,360,12)
        self.assertEqual([e.time for e in a],[.65,2.65,4.65])
        self.assertEqual([e.seed for e in a],[12,13,14])
        self.assertAlmostEqual(b[0].radius,2*a[0].radius)
        self.assertEqual(duel_impact_events(.65,640,360),())
    def test_overlay_active_only_at_hit(self):
        event=duel_impact_events(1,160,90)
        for time,expected in [(0.4,False),(.74,True)]:
            frame=duel_frame(time,160,90)
            self.assertEqual(impact_overlay(frame,time,event).tobytes()!=frame.tobytes(),expected)
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_actual_export(self):
        with tempfile.TemporaryDirectory() as d, patch("video_engine.duel_movie.profile",
                return_value=RenderProfile(160,90,8,1,1)):
            p=Path(d)/"duel.mp4"
            self.assertEqual(make_duel(p,1,extra_impacts=True,impact_seed=11),8)
            self.assertGreater(p.stat().st_size,0)

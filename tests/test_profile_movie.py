import unittest
from unittest.mock import patch
from video_engine.profile_movie import render_profile_movie

class ProfileMovieTests(unittest.TestCase):
    def test_profile_wiring(self):
        with patch("video_engine.profile_movie.render_frames",return_value=iter(())) as r, patch("video_engine.profile_movie.encode_mp4",return_value=48) as e:
            self.assertEqual(render_profile_movie("unused.mp4",2,"preview"),48)
            self.assertEqual(r.call_args.args[1:5],(2,24,640,360))
            self.assertEqual(e.call_args.args[2:],(640,360,24))

import unittest
from video_engine.cinematic import cinematic_frame

class CinematicTests(unittest.TestCase):
    def test_size_and_motion(self):
        a=cinematic_frame(0,160,90)
        b=cinematic_frame(.6,160,90)
        self.assertEqual(a.size,(160,90))
        self.assertEqual(a.mode,"RGBA")
        self.assertNotEqual(a.tobytes(),b.tobytes())
    def test_deterministic(self):
        self.assertEqual(cinematic_frame(.4,160,90).tobytes(),cinematic_frame(.4,160,90).tobytes())

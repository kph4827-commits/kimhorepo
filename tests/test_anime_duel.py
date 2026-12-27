import unittest
from video_engine.anime_duel import duel_frame

class AnimeDuelTests(unittest.TestCase):
    def test_motion(self):
        a=duel_frame(0,160,90)
        b=duel_frame(.65,160,90)
        self.assertEqual(a.size,(160,90))
        self.assertEqual(a.mode,"RGBA")
        self.assertNotEqual(a.tobytes(),b.tobytes())
        self.assertEqual(b.tobytes(),duel_frame(.65,160,90).tobytes())

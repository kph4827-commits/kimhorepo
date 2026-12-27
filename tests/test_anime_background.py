import unittest
from video_engine.anime_background import night_background

class BackgroundTests(unittest.TestCase):
    def test_background(self):
        a=night_background(160,90,0)
        self.assertEqual(a.size,(160,90))
        self.assertEqual(a.tobytes(),night_background(160,90,0).tobytes())
        self.assertNotEqual(a.tobytes(),night_background(160,90,2).tobytes())

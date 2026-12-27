import unittest
from PIL import Image
from video_engine.anime_fighter import anime_fighter

class AnimeFighterTests(unittest.TestCase):
    def test_render(self):
        a=Image.new("RGBA",(320,180))
        b=anime_fighter(a,160,150)
        self.assertEqual(b.size,a.size)
        self.assertIsNotNone(b.getbbox())
        self.assertNotEqual(b.tobytes(),anime_fighter(a,160,150,direction=-1).tobytes())

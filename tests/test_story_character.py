import unittest
from PIL import Image
from video_engine.storyboard import Shot,shot_at
from video_engine.character import Character,draw_character
from video_engine.cel import cel_shade

class StoryCharacterTests(unittest.TestCase):
    def test_story(self):
        a,b=Shot("intro",2),Shot("action",3)
        self.assertEqual(shot_at([a,b],2.5),(b,.5))
        self.assertEqual(shot_at([a,b],5),(None,0))
    def test_character(self):
        c=Character("hero","unused.png")
        a=Image.new("RGBA",(32,32))
        b=Image.new("RGBA",(8,8),"red")
        self.assertEqual(draw_character(a,c,b,16,16).getpixel((16,16)),(255,0,0,255))
    def test_cel(self):
        a=Image.new("RGBA",(8,8),(120,130,140,123))
        self.assertEqual(cel_shade(a).getpixel((3,3))[3],123)

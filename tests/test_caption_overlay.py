import unittest
from unittest.mock import patch
from PIL import Image,ImageFont
from video_engine.story_continuity import Scene,Dialogue,compile_story
from video_engine.storyboard import Shot
from video_engine.caption_overlay import CaptionOverlay
from video_engine.story_movie import export_story_movie

# Use Pillow's packaged default font for layout tests, not a system font.
class CaptionOverlayTests(unittest.TestCase):
    def setUp(self):
        self.story=compile_story(["A"],[Scene(Shot("silent",1),("A",)),Scene(Shot("voice",1),("A",),dialogue=(Dialogue("A","Hello there"),))])
        self.font=ImageFont.load_default()
    def test_active_interval_and_layout(self):
        im=Image.new("RGBA",(160,90),"blue")
        with patch("video_engine.caption_overlay.ImageFont.truetype",return_value=self.font):
            cap=CaptionOverlay(self.story,160,90,"unused",font_size=12)
        self.assertEqual(cap.apply(im,.9).tobytes(),im.tobytes())
        self.assertNotEqual(cap.apply(im,1.).tobytes(),im.tobytes())
        self.assertEqual(cap.apply(im,2.).tobytes(),im.tobytes())
    def test_movie_burn_in(self):
        registry={name:lambda t,w,h:Image.new("RGBA",(w,h),"blue") for name in ("silent","voice")}
        frames=[]
        with patch("video_engine.caption_overlay.ImageFont.truetype",return_value=self.font),patch("video_engine.story_movie.encode_mp4",side_effect=lambda f,*a:frames.extend(f) or len(frames)):
            n=export_story_movie(self.story,registry,"unused",width=160,height=90,fps=2,caption_font="unused",caption_font_size=12)
        self.assertEqual(n.frames,4)
        self.assertEqual(frames[0],frames[1]);self.assertNotEqual(frames[1],frames[2])
    def test_too_small(self):
        with patch("video_engine.caption_overlay.ImageFont.truetype",return_value=self.font):
            with self.assertRaises(ValueError):CaptionOverlay(self.story,12,10,"unused",font_size=24)

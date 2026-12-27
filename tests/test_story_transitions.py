import unittest
from unittest.mock import patch
from PIL import Image
from video_engine.story_continuity import Scene,compile_story
from video_engine.storyboard import Shot
from video_engine.story_movie import export_story_movie

class StoryTransitionTests(unittest.TestCase):
    def render(self,transition):
        s=compile_story(["A"],[Scene(Shot("red",1),("A",)),Scene(Shot("blue",1,transition=transition),("A",))])
        registry={name:lambda t,w,h,c=name:Image.new("RGBA",(w,h),c) for name in ("red","blue")}
        frames=[]
        with patch("video_engine.story_movie.encode_mp4",side_effect=lambda f,*a:frames.extend(f) or len(frames)):
            r=export_story_movie(s,registry,"unused",width=4,height=4,fps=4,transition_seconds=.5)
        return r,[Image.frombytes("RGBA",(4,4),b) for b in frames]
    def test_fade(self):
        r,f=self.render("fade")
        self.assertEqual(r.frames,8)
        self.assertEqual(r.shots,(("red",4),("blue",4)))
        self.assertEqual(f[4].getpixel((0,0)),(255,0,0,255))
        self.assertEqual(f[5].getpixel((0,0)),(127,0,127,255))
        self.assertEqual(f[6].getpixel((0,0)),(0,0,255,255))
    def test_wipe(self):
        _,f=self.render("wipe")
        self.assertEqual(f[5].getpixel((0,0)),(0,0,255,255))
        self.assertEqual(f[5].getpixel((3,0)),(255,0,0,255))
    def test_cut(self):
        _,f=self.render("cut")
        self.assertEqual(f[4].getpixel((0,0)),(0,0,255,255))

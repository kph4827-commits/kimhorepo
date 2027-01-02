import unittest
from unittest.mock import patch
from PIL import Image
from video_engine.render_budgeted import auto_tile_rows
from video_engine.project import make_movie

class AutoTileTests(unittest.TestCase):
    def test_adaptive(self):
        a=auto_tile_rows(1920,1080);b=auto_tile_rows(3840,2160)
        self.assertGreater(a,b)
        self.assertLessEqual(b*3840*32,8*1024**2)
        self.assertEqual(auto_tile_rows(32,10),10)
    def test_limits(self):
        with self.assertRaises(MemoryError):auto_tile_rows(4000,3000,workspace_bytes=1000)
        with self.assertRaises(ValueError):auto_tile_rows(0,15)
    def test_project_auto_equivalence(self):
        im=Image.new("RGBA",(20,20),"cyan")
        with patch("video_engine.project.encode_mp4",side_effect=lambda frames,*args:list(frames)):
            kw=dict(width=64,height=32,fps=3,seconds=1,transition=0,budgeted=True)
            self.assertEqual(make_movie([im],"unused",tile_rows="auto",tile_workspace_bytes=64*32*3,**kw),
                             make_movie([im],"unused",tile_rows=3,**kw))

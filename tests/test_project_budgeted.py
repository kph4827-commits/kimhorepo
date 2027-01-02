import tempfile
import unittest
import shutil
from pathlib import Path
from PIL import Image
from unittest.mock import patch
from video_engine.project import make_movie
from video_engine.render_budgeted import render_budgeted

class ProjectBudgetedTests(unittest.TestCase):
    def test_budgeted_dispatch_and_output(self):
        with tempfile.TemporaryDirectory() as d, patch(
             "video_engine.project.render_budgeted", wraps=render_budgeted) as planner, patch(
             "video_engine.project.encode_mp4", side_effect=lambda frames,*args:len(list(frames))):
            self.assertEqual(make_movie([Image.new("RGB",(16,16),"navy")],Path(d)/"out.mp4",
                 width=32,height=32,fps=4,seconds=1,transition=0,budgeted=True,memory_bytes=1024*1024),4)
            self.assertEqual(planner.call_args.kwargs["scratch_buffers"],12)
    def test_low_budget_rejected(self):
        with patch("video_engine.project.encode_mp4", side_effect=lambda frames,*a:list(frames)):
            with self.assertRaises(MemoryError):
                make_movie([Image.new("RGB",(16,16))],"unused.mp4",width=32,height=32,
                       fps=1,seconds=1,transition=0,budgeted=True,memory_bytes=4096)
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_actual_video(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"movie.mp4"
            n=make_movie([Image.new("RGB",(16,16),"teal")],p,width=64,height=64,fps=4,
                seconds=1,transition=0,budgeted=True)
            self.assertEqual(n,4)
            self.assertGreater(p.stat().st_size,0)

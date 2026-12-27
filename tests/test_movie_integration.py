import shutil,tempfile,unittest
from pathlib import Path
from PIL import Image
from video_engine.project import make_movie

@unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg unavailable")
class MovieIntegrationTests(unittest.TestCase):
    def test_movie(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"movie.mp4"
            n=make_movie([Image.new("RGB",(32,32),"red"),Image.new("RGB",(32,32),"blue")],p,width=64,height=64,fps=4,seconds=1,transition=.5)
            self.assertEqual(n,8)
            self.assertGreater(p.stat().st_size,0)

import tempfile
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image,ImageDraw
from video_engine.camera_track import CameraKey,CameraTrack
from video_engine.camera_movie import export_camera_movie

class CameraMovieTests(unittest.TestCase):
    def track(self):return CameraTrack([CameraKey(0,1,0,0),CameraKey(1,2,1,1)])
    def image(self):
        im=Image.new("RGB",(64,64),"navy");ImageDraw.Draw(im).rectangle((0,0,31,31),fill="orange");return im
    def test_render_and_inspect(self):
        frames=[]
        with patch("video_engine.camera_movie.encode_mp4",side_effect=lambda f,*a:frames.extend(f) or len(frames)):
            r=export_camera_movie(self.image(),self.track(),"unused",width=32,height=32,fps=5,duration=1,inspect=True)
            self.assertEqual(r.frames,5)
            self.assertEqual(r.quality["frames"],5)
            self.assertNotEqual(frames[0],frames[-1])
            self.assertIn("passed",r.gate)
    def test_invalid(self):
        with self.assertRaises(TypeError):export_camera_movie(self.image(),None,"unused",width=32,height=32,fps=2,duration=1)
        with self.assertRaises(ValueError):export_camera_movie(self.image(),self.track(),"unused",width=31,height=32,fps=2,duration=1)
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_real_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"camera.mp4"
            r=export_camera_movie(self.image(),self.track(),p,width=64,height=64,fps=4,duration=1)
            self.assertEqual(r.frames,4)
            self.assertGreater(p.stat().st_size,0)

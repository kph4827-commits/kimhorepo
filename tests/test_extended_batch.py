import unittest,tempfile
from pathlib import Path
from PIL import Image
from video_engine.physics import ballistic,damped,reflect
from video_engine.masks import ellipse_mask,apply_mask,invert_mask
from video_engine.background import gradient,speed_lines
from video_engine.export_gif import export_gif
from video_engine.diagnostics import capabilities

class ExtendedBatchTests(unittest.TestCase):
    def test_physics(self):
        self.assertEqual(ballistic((0,0),(2,3),0),(0,0))
        self.assertEqual(damped(1,0,0),1)
        self.assertEqual(reflect((0,1),(0,-1),1),(0,-1))
    def test_masks(self):
        m=ellipse_mask((16,16),(4,4,12,12))
        a=apply_mask(Image.new("RGBA",(16,16),"red"),m)
        self.assertEqual(a.getpixel((0,0))[3],0)
        self.assertEqual(invert_mask(m).getpixel((0,0)),255)
    def test_background(self):
        self.assertEqual(gradient((8,8),(0,0,0),(255,255,255)).getpixel((0,7)),(255,255,255,255))
        self.assertEqual(speed_lines((8,8),1).size,(8,8))
    def test_gif(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.gif"
            export_gif([Image.new("RGB",(8,8),"red"),Image.new("RGB",(8,8),"blue")],p)
            with Image.open(p) as im:self.assertEqual(im.n_frames,2)
    def test_diagnostics(self):
        self.assertIn("python",capabilities())

import unittest,tempfile
from pathlib import Path
from PIL import Image
from video_engine.assets import fit_image
from video_engine.layers import Layer,compose
from video_engine.progress import track_frames
from video_engine.manifest import save_manifest,load_manifest

class SupportTests(unittest.TestCase):
    def test_assets(self):
        self.assertEqual(fit_image(Image.new("RGB",(4,8)),(16,16)).size,(16,16))
    def test_layers(self):
        im=Image.new("RGBA",(2,2),"red")
        self.assertEqual(compose((4,4),[Layer(im,1,1)]).getpixel((1,1)),(255,0,0,255))
    def test_progress(self):
        reports=[]
        self.assertEqual(list(track_frames([b"a",b"b"],2,reports.append)),[b"a",b"b"])
        self.assertEqual(reports[-1]["completed"],2)
    def test_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.json"
            save_manifest(p,{"fps":30})
            self.assertEqual(load_manifest(p),{"fps":30})

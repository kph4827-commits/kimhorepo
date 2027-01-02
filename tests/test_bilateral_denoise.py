import tempfile,unittest,os
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine.blender_smoke import render_blender_motion_smoke,_bilateral_denoise_image,_filter_unique_pngs
class BilateralDenoiseTests(unittest.TestCase):
    def test_invalid_or_double_filter_rejects_before_renderer(self):
        with patch("shutil.which",side_effect=AssertionError("renderer started")):
            for options in ({"bilateral_sigma":True},{"bilateral_sigma":81},{"bilateral_sigma":float("nan")},{"bilateral_sigma":35,"denoise":True}):
                with self.assertRaisesRegex(ValueError,"Invalid bilateral denoise"):render_blender_motion_smoke(**options)
    def test_smoothing_edges_and_alpha(self):
        im=Image.new("RGBA",(8,8),(30,30,30,77));im.paste((220,220,220,90),(4,0,8,8));im.putpixel((1,1),(55,55,55,91))
        r=_bilateral_denoise_image(im,35)
        self.assertLess(r.getpixel((1,1))[0],55)
        self.assertLess(r.getpixel((3,4))[0],35)
        self.assertGreater(r.getpixel((4,4))[0],215)
        self.assertEqual(r.getchannel("A").tobytes(),im.getchannel("A").tobytes())
    def test_filters_shared_inode_once(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);Image.new("RGB",(8,8),(30,30,30)).save(p/"frame_000.png")
            os.link(p/"frame_000.png",p/"frame_001.png")
            self.assertEqual(_filter_unique_pngs(p,2,lambda im:_bilateral_denoise_image(im,35)),1)
            self.assertEqual((p/"frame_000.png").stat().st_ino,(p/"frame_001.png").stat().st_ino)

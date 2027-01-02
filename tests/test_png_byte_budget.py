import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine.blender_smoke import _inspect_motion_pngs,_median_denoise_image
class PNGByteBudget(unittest.TestCase):
    def test_unique_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"frame_000.png";b=root/"frame_001.png";c=root/"frame_002.png"
            im=Image.new("RGB",(8,8));im.paste("white",(0,0,4,8));im.save(a);os.link(a,b)
            im.paste("white",(4,0,8,4));im.save(c)
            budget=a.stat().st_size+c.stat().st_size
            self.assertEqual(_inspect_motion_pngs(root,3,(8,8),max_unique_png_bytes=budget)[3],2)
            with patch.object(Image,"open",wraps=Image.open) as opened:
                with self.assertRaisesRegex(ValueError,"Unique PNG byte"): _inspect_motion_pngs(root,3,(8,8),max_unique_png_bytes=budget-1)
                self.assertEqual(opened.call_count,1)
    def test_rgb_denoise_no_extra_conversion(self):
        im=Image.new("RGB",(8,8));im.paste("white",(0,0,4,8))
        with patch.object(Image.Image,"convert",side_effect=AssertionError("extra copy")):
            self.assertEqual(_median_denoise_image(im,15).size,im.size)

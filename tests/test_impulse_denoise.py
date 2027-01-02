import shutil
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from video_engine.glb_preview import _validate_preview_pngs,render_glb_character_preview
from test_glb_preview import sample

class ImpulseDenoiseTests(unittest.TestCase):
    def test_detail_and_alpha_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"frame.png"
            image=Image.new("RGBA",(24,24),(0,0,0,0))
            for y in range(3,21):
                for x in range(3,21):
                    image.putpixel((x,y),(100,110,120,255))
            image.putpixel((10,10),(125,110,120,255))
            image.putpixel((14,14),(255,255,255,255))
            image.putpixel((3,3),(230,210,70,128))
            image.save(p)
            _validate_preview_pngs([p],image.size,denoise=True,transparent_background=True,denoise_mode="impulse")
            with Image.open(p) as out:
                self.assertEqual(out.getpixel((10,10)),image.getpixel((10,10)))
                self.assertEqual(out.getpixel((14,14)),(100,110,120,255))
                self.assertEqual(out.getpixel((3,3)),image.getpixel((3,3)))
                self.assertEqual(out.getchannel("A").tobytes(),image.getchannel("A").tobytes())
    def test_invalid_mode_before_io(self):
        for kw in ({"denoise":True,"denoise_mode":"unknown"},{"denoise_mode":"impulse"}):
            with self.assertRaisesRegex(ValueError,"denoise mode"):
                render_glb_character_preview("missing.glb",**kw)
    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_actual_impulse_render(self):
        with tempfile.TemporaryDirectory() as d:
            asset=Path(d)/"one.glb";sample(asset,colored=True)
            out=Path(d)/"preview.png"
            r=render_glb_character_preview(asset,output_path=out,resolution=(64,64),samples=2,
                denoise=True,denoise_mode="impulse",transparent_background=True)
            self.assertEqual(r["denoise_method"],"cpu_impulse_median_3x3")
            with Image.open(out) as im:self.assertEqual(im.getchannel("A").getextrema(),(0,255))

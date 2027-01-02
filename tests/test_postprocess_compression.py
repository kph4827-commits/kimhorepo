import os,tempfile,unittest
from pathlib import Path
from PIL import Image
from video_engine.blender_smoke import _filter_unique_pngs,render_blender_motion_smoke
class PostprocessCompressionTests(unittest.TestCase):
    def test_lossless_and_hardlink(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);im=Image.new("RGB",(64,64));im.putdata([(i%256,(i//64)*4,100) for i in range(4096)])
            ref=im.tobytes();im.save(p/"frame_000.png");os.link(p/"frame_000.png",p/"frame_001.png")
            self.assertEqual(_filter_unique_pngs(p,2,lambda x:x.copy(),compress_level=1),1)
            for i in range(2):
                with Image.open(p/f"frame_{i:03}.png") as got:self.assertEqual(got.tobytes(),ref)
            self.assertEqual((p/"frame_000.png").stat().st_ino,(p/"frame_001.png").stat().st_ino)
        for level in (True,-1,10):
            with self.assertRaisesRegex(ValueError,"postprocess PNG compression"):render_blender_motion_smoke(denoise=True,postprocess_png_compression=level)
        with self.assertRaises(ValueError):render_blender_motion_smoke(postprocess_png_compression=1)

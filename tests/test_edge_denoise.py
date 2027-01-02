import unittest,shutil
from PIL import Image
from video_engine.blender_smoke import _median_denoise_image,render_blender_motion_smoke
class EdgeDenoise(unittest.TestCase):
    def test_detail_guard(self):
        im=Image.new("RGBA",(5,5),(0,0,0,255))
        im.putpixel((2,2),(255,255,255,100))
        self.assertEqual(_median_denoise_image(im,32).getpixel((2,2)),(255,255,255,100))
        self.assertEqual(_median_denoise_image(im).getpixel((2,2)),(0,0,0,255))
        im.putpixel((2,2),(15,15,15,100))
        self.assertEqual(_median_denoise_image(im,32).getpixel((2,2)),(0,0,0,100))
        with self.assertRaises(ValueError):render_blender_motion_smoke(denoise_edge_threshold=32)
    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_render(self):
        r=render_blender_motion_smoke(frames=2,resolution=(64,64),samples=2,lighting="studio",denoise=True,denoise_edge_threshold=32)
        self.assertEqual((r["status"],r["denoise_edge_threshold"],r["denoised_unique_frames"]),("pass",32,2))

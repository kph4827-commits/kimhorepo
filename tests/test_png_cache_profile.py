import os,tempfile,unittest,shutil
from pathlib import Path
from PIL import Image
from video_engine.blender_smoke import _inspect_motion_pngs,render_blender_motion_smoke
class PNGCacheProfile(unittest.TestCase):
    def test_cache_tradeoff(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for i,box in enumerate(((0,0,4,8),(4,0,8,8),(0,0,8,4))):
                im=Image.new("RGB",(8,8));im.paste("white",box);im.save(p/f"frame_{i:03d}.png")
            for i in range(3,9):os.link(p/f"frame_{i%3:03d}.png",p/f"frame_{i:03d}.png")
            a=_inspect_motion_pngs(p,9,(8,8));b=_inspect_motion_pngs(p,9,(8,8),png_cache_frames=3)
            self.assertEqual(a[:3],b[:3]);self.assertEqual((a[3],b[3]),(4,3));print("PNG_DECODES cache2=4 cache3=3")
    @unittest.skipUnless(shutil.which("blender"),"Blender absent")
    def test_moonlight(self):
        r=render_blender_motion_smoke(frames=2,resolution=(64,64),samples=1,lighting="moonlight",png_cache_frames=3)
        self.assertEqual(r["lighting"],"moonlight");self.assertEqual(r["png_cache_frames"],3)

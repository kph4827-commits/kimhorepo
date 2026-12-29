import os,tempfile,unittest,shutil
from pathlib import Path
from PIL import Image
from video_engine.blender_smoke import _inspect_motion_pngs,render_blender_motion_smoke
class LazyPNGPair(unittest.TestCase):
    def test_evicted_pairs_and_new_pair(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);order=[0,1,2,0,1,2,0,3,1,3,2]
            for n,box in enumerate(((0,0,4,8),(4,0,8,8),(0,0,8,4),(0,4,8,8))):
                im=Image.new("RGB",(8,8));im.paste("white",box);im.save(p/f"src{n}.png")
            for i,n in enumerate(order):os.link(p/f"src{n}.png",p/f"frame_{i:03d}.png")
            a=_inspect_motion_pngs(p,len(order),(8,8),png_cache_frames=1)
            b=_inspect_motion_pngs(p,len(order),(8,8),png_cache_frames=4)
            self.assertEqual(a[:3],b[:3]);self.assertEqual(b[3],4);self.assertLess(a[3],len(order)+2)
    @unittest.skipUnless(shutil.which("blender"),"Blender absent")
    def test_side_profile(self):
        self.assertEqual(render_blender_motion_smoke(frames=2,resolution=(64,64),samples=1,camera="side_profile")["camera"],"side_profile")

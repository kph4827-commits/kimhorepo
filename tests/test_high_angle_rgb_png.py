import tempfile,shutil,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine.blender_smoke import render_blender_motion_smoke,_inspect_motion_pngs
class HighAngleRGB(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_actual_high_angle(self):
        r=render_blender_motion_smoke(frames=2,resolution=(64,64),samples=1,camera="high_angle")
        self.assertEqual((r["status"],r["camera"],r["rendered_frames"]),("pass","high_angle",2))
    def test_rgb_png_no_copy(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for i in range(2):
                im=Image.new("RGB",(16,16),"black");im.paste("white",(i,0,i+8,16));im.save(root/f"frame_{i:03d}.png")
            with patch.object(Image.Image,"convert",side_effect=AssertionError("unneeded RGB conversion")):
                changes,_,_,count=_inspect_motion_pngs(root,2,(16,16))
            self.assertEqual(count,2);self.assertGreater(changes[0],0)

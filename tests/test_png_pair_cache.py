import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image,ImageChops
from video_engine.blender_smoke import _inspect_motion_pngs
class PNGPairCache(unittest.TestCase):
    def test_symmetric_pair_once(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for i,box in enumerate(((0,0,4,8),(4,0,8,8))):
                im=Image.new("RGB",(8,8));im.paste("white",box);im.save(root/f"frame_{i:03d}.png")
            for i in range(2,8):os.link(root/f"frame_{i%2:03d}.png",root/f"frame_{i:03d}.png")
            stats={}
            with patch.object(ImageChops,"difference",wraps=ImageChops.difference) as diff:
                changes,_,_,decoded=_inspect_motion_pngs(root,8,(8,8),stats=stats)
            self.assertEqual((changes,decoded,diff.call_count),([1.]*7,2,1))
            self.assertEqual(stats["png_difference_evaluations"],1)

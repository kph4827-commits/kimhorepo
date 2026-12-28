import os,tempfile,unittest
from pathlib import Path
from PIL import Image
from video_engine.blender_smoke import _inspect_motion_pngs
class PNGValidationReuse(unittest.TestCase):
    def test_links_and_copies(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"frame_000.png"
            im=Image.new("RGB",(8,8));im.paste("white",(0,0,4,8));im.save(p)
            os.link(p,root/"frame_001.png")
            (root/"frame_002.png").write_bytes(p.read_bytes())
            changes,sizes,unique,decoded=_inspect_motion_pngs(root,3,(8,8))
            self.assertEqual((changes,decoded,len(unique)),([0.,0.],2,2))
            self.assertRaises(ValueError,_inspect_motion_pngs,root,3,(16,8))

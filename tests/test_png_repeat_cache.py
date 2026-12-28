import os,tempfile,unittest
from pathlib import Path
from PIL import Image
from video_engine.blender_smoke import _inspect_motion_pngs
class RepeatPNGCache(unittest.TestCase):
    def test_nonconsecutive_inode_cache_is_bounded(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"frame_000.png";b=root/"frame_001.png";c=root/"frame_004.png"
            for path,box in [(a,(0,0,4,8)),(b,(4,0,8,8)),(c,(0,0,8,4))]:
                im=Image.new("RGB",(8,8));im.paste("white",box);im.save(path)
            for path,i in [(a,2),(b,3),(a,5)]:os.link(path,root/f"frame_{i:03d}.png")
            changes,_,unique,decoded=_inspect_motion_pngs(root,6,(8,8))
            self.assertEqual(changes,[1.,1.,1.,.5,.5])
            self.assertEqual((len(unique),decoded),(3,4))

import shutil,tempfile,unittest
from pathlib import Path
from video_engine.blender_smoke import render_blender_motion_smoke
class ContractRenderTests(unittest.TestCase):
    def test_invalid_contract(self):
        with self.assertRaises(ValueError):render_blender_motion_smoke(motion={})
    @unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
    def test_two_bone_render_and_publish(self):
        poses=[{"shoulder":[.61,0,1.65],"elbow":[.61,0,1.25],"hand":[.61,-.4,1.25]},
               {"shoulder":[.61,0,1.65],"elbow":[.61,-.4,1.65],"hand":[.61,-.4,2.05]}]
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"motion.mp4"
            r=render_blender_motion_smoke(frames=2,encode=True,motion={"schema_version":1,"fps":24,"poses":poses},output_path=out)
            self.assertEqual(r["encoded"]["bytes"],out.stat().st_size)
            with self.assertRaises(FileExistsError):render_blender_motion_smoke(frames=2,encode=True,output_path=out)

import shutil,subprocess,tempfile,unittest
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import inspect_clip_seams
@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
class SeamTests(unittest.TestCase):
    def test_sudden_cut(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for i,v in enumerate((50,54,220,225)):Image.new("RGB",(32,32),(v,v,v)).save(root/f"f{i}.png")
            p=root/"test.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-framerate","24","-i",str(root/"f%d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(p)],check=True,timeout=20)
            r=inspect_clip_seams(p,[1,2]);self.assertFalse(r["passed"])
            self.assertTrue(r["seams"][0]["passed"]);self.assertFalse(r["seams"][1]["passed"])
            with self.assertRaises(ValueError):inspect_clip_seams(p,[4])

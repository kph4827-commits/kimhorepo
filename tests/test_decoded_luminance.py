import shutil,subprocess,tempfile,unittest
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import inspect_mp4
@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
class DecodedLuminanceTests(unittest.TestCase):
    def test_real_h264(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for i,v in enumerate((0,0,220,0,220)):
                Image.new("RGB",(32,32),(v,v,v)).save(root/f"f{i}.png")
            path=root/"test.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-framerate","24","-i",str(root/"f%d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(path)],check=True,timeout=20)
            r=inspect_mp4(path,luminance=True)
            self.assertEqual(r["quality"]["frames"],5)
            self.assertEqual(r["luminance"]["dark_frames"],3)
            self.assertEqual(r["luminance"]["longest_dark_run"],2)
            self.assertEqual(r["luminance"]["alternating_brightness_candidates"],2)
            self.assertNotIn("luminance",inspect_mp4(path))

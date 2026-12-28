import shutil,subprocess,tempfile,unittest
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import validate_render_delivery
@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
class DeliveryTests(unittest.TestCase):
    def test_actual_delivery(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for i,v in enumerate((80,100,120)):Image.new("RGB",(32,32),(v,v,v)).save(root/f"f{i}.png")
            p=root/"test.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-framerate","24","-i",str(root/"f%d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(p)],check=True,timeout=20)
            self.assertTrue(validate_render_delivery(p,width=32,height=32,frames=3,fps=24)["passed"])
            r=validate_render_delivery(p,width=64,height=32,frames=4,fps=30)
            self.assertFalse(r["passed"]);self.assertEqual(set(r["reasons"]),{"resolution","frame_count","cadence"})

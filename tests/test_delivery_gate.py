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

    def test_static_run_policy_and_bounded_inspection(self):
        from unittest.mock import patch
        r={"width":32,"height":32,"codec":"h264","quality":{"frames":4,"longest_static_pairs":3},"timing":{"passed":True},"luminance":{"dark_fraction":0,"alternating_brightness_candidates":0}}
        with patch("video_engine.decoded_quality.inspect_mp4",return_value=r) as inspect:
            args=dict(width=32,height=32,frames=4,fps=24)
            self.assertTrue(validate_render_delivery("x",**args)["passed"])
            bad=validate_render_delivery("x",**args,max_longest_static_pairs=2,max_decoded_rgb_bytes=12288)
            self.assertEqual(bad["reasons"],["static_run"])
            self.assertEqual(inspect.call_args.kwargs["max_decoded_rgb_bytes"],12288)
            self.assertTrue(validate_render_delivery("x",**args,max_longest_static_pairs=3)["passed"])
            with self.assertRaisesRegex(ValueError,"static run limit"):validate_render_delivery("x",**args,max_longest_static_pairs=True)

import unittest, tempfile, subprocess, shutil
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine.decoded_quality import inspect_mp4

class InspectRGBBudget(unittest.TestCase):
    def test_payload_limit_and_no_early_decode(self):
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *args:(Image.new("RGB",(4,4),(i,i,i)) for i in range(4))) as decode:
            with self.assertRaisesRegex(ValueError,"budget exceeded"):inspect_mp4("x",max_decoded_rgb_bytes=95)
            decode.assert_not_called()
            with self.assertRaisesRegex(ValueError,"budget exceeded"):inspect_mp4("x",max_decoded_rgb_bytes=191)
            r=inspect_mp4("x",max_decoded_rgb_bytes=192)
            self.assertEqual(r["processed_rgb_bytes"],192)
            self.assertEqual(r["quality"]["frames"],4)
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_real_encode_and_decode(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"sample.mp4"
            subprocess.run(["ffmpeg","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","16x16","-r","24","-i","pipe:0","-frames:v","4","-c:v","libx264","-pix_fmt","yuv420p",str(p)],input=b"".join(bytes([i*40,100,60])*256 for i in range(4)),check=True)
            r=inspect_mp4(p,max_decoded_rgb_bytes=3072)
            self.assertEqual((r["quality"]["frames"],r["processed_rgb_bytes"]),(4,3072))
            with self.assertRaisesRegex(ValueError,"budget exceeded"):inspect_mp4(p,max_decoded_rgb_bytes=3071)

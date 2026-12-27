import unittest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine.decoded_quality import compare_mp4
from video_engine.encode import encode_mp4

class SourceQualityTests(unittest.TestCase):
    def test_exact_and_error(self):
        actual=Image.new("RGB",(2,2),(10,10,10))
        with patch("video_engine.decoded_quality._metadata",return_value=("unused",2,2,"test")),patch(
            "video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(x for x in [actual])):
            result=compare_mp4("unused",[actual])
            self.assertTrue(result["exact"]);self.assertIsNone(result["psnr_db"])
            result=compare_mp4("unused",[Image.new("RGB",(2,2),(20,20,20))])
            self.assertEqual(result["mse"],100);self.assertEqual(result["mae"],10)
    def test_mismatch(self):
        with patch("video_engine.decoded_quality._metadata",return_value=("unused",2,2,"test")),patch(
            "video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(x for x in [Image.new("RGB",(2,2))])):
            with self.assertRaisesRegex(ValueError,"count mismatch"):compare_mp4("unused",[])
            with self.assertRaisesRegex(ValueError,"size mismatch"):compare_mp4("unused",[Image.new("RGB",(3,2))])
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_actual_h264(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out.mp4";refs=[Image.new("RGBA",(32,32),(i,90,20,255)) for i in (20,40,60)]
            encode_mp4((x.tobytes() for x in refs),p,32,32,3)
            r=compare_mp4(p,refs)
            self.assertEqual(r["frames"],3)
            self.assertLess(r["mae"],5)

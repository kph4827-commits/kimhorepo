import unittest,tempfile,shutil
from pathlib import Path
from PIL import Image,ImageDraw
from video_engine.encode import encode_mp4
from video_engine.decoded_quality import compare_timed_mp4
from video_engine.shot_quality import ShotQualityAccumulator
class ShotStructureTests(unittest.TestCase):
    def test_structural_only_failure(self):
        a=ShotQualityAccumulator([("a",0,1),("b",1,2)],min_block_ssim=.9)
        a.add(.5,0,1,False,False,.8)
        r=a.report()["shots"];self.assertFalse(r[0]["passed"]);self.assertEqual(r[0]["structural_bad_frames"],1);self.assertIsNone(r[1]["min_block_ssim"])
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_mp4_structural_gate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"clip.mp4";a=Image.new("RGBA",(32,32),"black");ImageDraw.Draw(a).rectangle((0,0,15,31),fill="white")
            b=a.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            encode_mp4((im.tobytes() for im in (a,a,a,a)),p,32,32,4)
            refs=[(0,a),(.25,a),(.5,b),(.75,a)]
            r=compare_timed_mp4(p,refs,max_frame_mae=255,min_frame_block_ssim=.8,shot_windows=[("first",0,.5),("last",.5,1)])
            self.assertEqual(r["pixel_bad_frames"],0);self.assertEqual(r["structural_bad_frames"],1)
            self.assertTrue(r["shots"][0]["passed"]);self.assertFalse(r["shots"][1]["passed"])

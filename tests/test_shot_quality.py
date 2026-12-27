import unittest,tempfile,shutil
from pathlib import Path
from PIL import Image
from video_engine.shot_quality import ShotQualityAccumulator
from video_engine.decoded_quality import compare_timed_mp4
from video_engine.encode import encode_mp4

class ShotQualityTests(unittest.TestCase):
    def test_gaps_empty_and_overlap(self):
        a=ShotQualityAccumulator([("a",0,.5),("b",1,2)])
        a.add(.1,0,1,False,False);a.add(.7,5,10,True,True)
        r=a.report();self.assertEqual(r["unassigned_frames"],1)
        self.assertIsNone(r["shots"][1]["passed"])
        with self.assertRaises(ValueError):ShotQualityAccumulator([("a",0,1),("b",.5,2)])
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_localize_bad_shot(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"video.mp4";images=[Image.new("RGBA",(16,16),(i*20,50,100,255)) for i in range(4)]
            encode_mp4((im.tobytes() for im in images),p,16,16,4)
            refs=[(i/4,im) for i,im in enumerate(images)]
            refs[2]=(.5,Image.new("RGBA",(16,16),"white"))
            r=compare_timed_mp4(p,refs,shot_windows=[("first",0,.5),("second",.5,1)])
            self.assertTrue(r["shots"][0]["passed"]);self.assertFalse(r["shots"][1]["passed"])
            self.assertEqual(r["shots"][1]["pixel_bad_frames"],1)

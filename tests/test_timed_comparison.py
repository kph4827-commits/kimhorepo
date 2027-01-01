import unittest,tempfile,shutil
from pathlib import Path
from PIL import Image
from video_engine.encode import encode_mp4
from video_engine.decoded_quality import compare_timed_mp4

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class TimedComparisonTests(unittest.TestCase):
    def test_actual_and_joint_error(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"video.mp4"
            images=[Image.new("RGBA",(16,16),(i*50,30,70,255)) for i in range(4)]
            encode_mp4((im.tobytes() for im in images),p,16,16,4)
            r=compare_timed_mp4(p,((i/4,im) for i,im in enumerate(images)))
            self.assertTrue(r["passed"]);self.assertEqual(r["frames"],4)
            refs=[(i/4,im) for i,im in enumerate(images)]
            refs[1]=(.3,Image.new("RGBA",(16,16),"white"))
            r=compare_timed_mp4(p,refs)
            self.assertEqual((r["timing_bad_frames"],r["pixel_bad_frames"],r["joint_bad_frames"]),(1,1,1))
    def test_count_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"video.mp4";im=Image.new("RGBA",(16,16),"red")
            encode_mp4((im.tobytes() for _ in range(2)),p,16,16,2)
            with self.assertRaisesRegex(ValueError,"count mismatch"):compare_timed_mp4(p,[(0,im)])

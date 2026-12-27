import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine.temporal_quality import TemporalAccumulator,temporal_report
from video_engine.camera_movie import export_camera_movie
from video_engine.camera_track import CameraKey,CameraTrack
from video_engine.decoded_quality import inspect_mp4
from video_engine.encode import encode_mp4

class DecodedQualityTests(unittest.TestCase):
    def test_accumulator_equivalent(self):
        images=[Image.new("RGB",(8,8),(v,v,v)) for v in (0,0,5,255,255)]
        a=TemporalAccumulator()
        for im in images:a.add(im)
        self.assertEqual(a.report(),temporal_report(images))
    def test_inspection_is_one_pass(self):
        calls=[]
        def source(i,t):
            calls.append(i);return Image.new("RGB",(32,32),(i*12,0,0))
        track=CameraTrack([CameraKey(0)])
        with patch("video_engine.camera_movie.encode_mp4",side_effect=lambda frames,*a:len(list(frames))):
            r=export_camera_movie(source,track,"unused",width=32,height=32,fps=5,duration=1,inspect=True)
        self.assertEqual(calls,list(range(5)))
        self.assertEqual(r.quality["frames"],5)
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_encoded_video(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.mp4"
            encode_mp4([bytes([0,0,0,255])*256]*2+[bytes([255,255,255,255])*256]*2,p,16,16,4)
            r=inspect_mp4(p)
            self.assertEqual(r["quality"]["frames"],4)
            self.assertEqual(r["codec"],"h264")
            self.assertEqual(r["quality"]["candidate_cuts"],1)
            with self.assertRaises(ValueError):inspect_mp4(p,max_pixels=50)

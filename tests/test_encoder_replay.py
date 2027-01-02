import unittest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch
from video_engine.encode import encode_replayable,EncoderFailure
from video_engine.project import make_movie
from PIL import Image

class EncoderReplayTests(unittest.TestCase):
    def test_hardware_retry_fresh_stream(self):
        attempts=[];created=[]
        def factory():
            created.append(1);return iter([b"frame1",b"frame2"])
        def encode(frames,*args,backend):
            attempts.append((backend,list(frames)))
            if backend!="libx264":raise EncoderFailure("simulated device failure")
            return 2
        with patch("video_engine.encode.choose_encoder",return_value="h264_nvenc"),patch("video_engine.encode.encode_mp4",side_effect=encode):
            self.assertEqual(encode_replayable(factory,"unused",16,16),2)
        self.assertEqual(len(created),2)
        self.assertEqual(attempts,[("h264_nvenc",[b"frame1",b"frame2"]),("libx264",[b"frame1",b"frame2"])])
    def test_no_retry_renderer_error_or_explicit(self):
        with patch("video_engine.encode.choose_encoder",return_value="h264_nvenc"),patch("video_engine.encode.encode_mp4",side_effect=ValueError("bad frame")) as e:
            with self.assertRaises(ValueError):encode_replayable(lambda:iter(()),"unused",16,16)
            self.assertEqual(e.call_count,1)
        with patch("video_engine.encode.choose_encoder",return_value="h264_nvenc"),patch("video_engine.encode.encode_mp4",side_effect=EncoderFailure("lost")) as e:
            with self.assertRaises(EncoderFailure):encode_replayable(lambda:iter(()),"unused",16,16,backend="h264_nvenc")
            self.assertEqual(e.call_count,1)
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_actual_project_retry_option(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out.mp4"
            n=make_movie([Image.new("RGB",(16,16),"blue")],p,width=32,height=32,fps=2,
                seconds=1,transition=0,retry_hardware=True,encoder_backend="libx264")
            self.assertEqual(n,2);self.assertGreater(p.stat().st_size,0)

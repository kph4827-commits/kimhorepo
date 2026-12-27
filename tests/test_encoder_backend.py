import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from video_engine.encoder_backend import EncoderProbe,choose_encoder,probe_encoder
from video_engine.encode import encode_mp4

class EncoderBackendTests(unittest.TestCase):
    def test_auto_fallback_order(self):
        with patch("video_engine.encoder_backend.probe_encoder",side_effect=lambda n:EncoderProbe(n,n=="libx264","test")) as p:
            self.assertEqual(choose_encoder("auto"),"libx264")
            self.assertEqual([a.args[0] for a in p.call_args_list],["h264_nvenc","h264_qsv","libx264"])
    def test_explicit_failure_before_consumption(self):
        with patch("video_engine.encoder_backend.probe_encoder",return_value=EncoderProbe("h264_nvenc",False,"no device")):
            def frames():
                self.fail("stream consumed before probe")
                yield b""
            with self.assertRaises(RuntimeError):encode_mp4(frames(),"unused.mp4",16,16,2,backend="h264_nvenc")
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_real_cpu(self):
        self.assertTrue(probe_encoder("libx264").available)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"cpu.mp4"
            self.assertEqual(encode_mp4([bytes([0,0,0,255])*256]*2,p,16,16,2,backend="libx264"),2)
            self.assertGreater(p.stat().st_size,0)

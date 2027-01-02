import tempfile,unittest,shutil
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine.encode import CPUEncodingProfile,encode_mp4,encode_replayable,EncoderFailure
from video_engine.project import make_movie

class CPUProfileTests(unittest.TestCase):
    def test_validation(self):
        for kw in ({"crf":-1},{"crf":52},{"crf":True},{"preset":"invalid"}):
            with self.assertRaises(ValueError):CPUEncodingProfile(**kw)
    def test_retry_keeps_profile(self):
        profile=CPUEncodingProfile(18,"fast");attempts=[]
        def fake(frames,*a,**kw):
            attempts.append(kw)
            if kw["backend"]!="libx264":raise EncoderFailure("test")
            return 1
        with patch("video_engine.encode.choose_encoder",return_value="h264_nvenc"),patch("video_engine.encode.encode_mp4",side_effect=fake):
            self.assertEqual(encode_replayable(lambda:iter([b"x"]),"unused",2,2,cpu_profile=profile),1)
        self.assertEqual(attempts,[{"backend":"h264_nvenc","cpu_profile":profile},{"backend":"libx264","cpu_profile":profile}])
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_actual_profile(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out.mp4"
            self.assertEqual(make_movie([Image.new("RGB",(16,16),"red")],p,width=32,height=32,fps=2,seconds=1,transition=0,cpu_profile=CPUEncodingProfile(20,"ultrafast")),2)
            self.assertGreater(p.stat().st_size,0)

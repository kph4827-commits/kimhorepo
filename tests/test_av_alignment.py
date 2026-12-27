import unittest,tempfile,shutil,wave
from pathlib import Path
from video_engine.av_alignment import av_alignment_report,inspect_av_alignment
from video_engine.encode import encode_mp4
from video_engine.audio import mux_audio
from video_engine.decoded_quality import inspect_mp4

def stream(kind,start="0",duration="1"):
    return dict(codec_type=kind,start_time=start,duration=duration)

class AVAlignmentTests(unittest.TestCase):
    def test_offset_and_missing(self):
        r=av_alignment_report([stream("video"),stream("audio",".12",".7")],tolerance_ms=80)
        self.assertFalse(r["passed"]);self.assertIn("start_offset",r["reasons"])
        self.assertIn("end_offset",r["reasons"]);self.assertIn("duration_difference",r["reasons"])
        self.assertFalse(av_alignment_report([stream("video")])["passed"])
        self.assertTrue(av_alignment_report([stream("video")],require_audio=False)["passed"])
        self.assertFalse(av_alignment_report([stream("video"),stream("audio","N/A")])["measurable"])
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_actual_mux(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);v=d/"v.mp4";a=d/"a.wav";out=d/"out.mp4"
            encode_mp4(iter([bytes([10,20,30,255])*256]*10),v,16,16,10)
            with wave.open(str(a),"wb") as f:
                f.setparams((1,2,16000,0,"NONE","not compressed"))
                f.writeframes(bytes(32000))
            mux_audio(v,a,out)
            self.assertTrue(inspect_av_alignment(out,tolerance_ms=100)["passed"])
            r=inspect_mp4(out,av_tolerance_ms=100)
            self.assertTrue(r["av_alignment"]["measurable"])

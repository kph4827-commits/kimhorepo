import unittest,tempfile,wave,shutil
from pathlib import Path
from video_engine.story_continuity import Scene,Dialogue,compile_story
from video_engine.storyboard import Shot
from video_engine.story_voice import write_dialogue_track

class VoiceResampleTests(unittest.TestCase):
    def story(self):
        return compile_story(["A"],[Scene(Shot("voice",1),("A",),dialogue=(Dialogue("A","안녕",.2,.6),))])
    def wav(self,p,n,rate=44100):
        with wave.open(str(p),"wb") as f:
            f.setparams((2,2,rate,0,"NONE","not compressed"));f.writeframes(b"\x10\x00\x20\x00"*n)
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_normalize_stereo(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);p=d/"stereo.wav";out=d/"out.wav";self.wav(p,4410)
            with self.assertRaises(ValueError):write_dialogue_track(self.story(),{0:p},out)
            r=write_dialogue_track(self.story(),{0:p},out,resample=True)
            self.assertEqual((r.total_samples,r.voiced_samples),(16000,1600))
            with wave.open(str(out),"rb") as f:self.assertEqual((f.getnchannels(),f.getframerate()),(1,16000))
    def test_reject_too_long(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);p=d/"stereo.wav";out=d/"out.wav";self.wav(p,44100)
            with self.assertRaisesRegex(ValueError,"exceeds cue"):write_dialogue_track(self.story(),{0:p},out,resample=True)
            self.assertFalse(out.exists())

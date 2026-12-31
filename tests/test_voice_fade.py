import unittest,tempfile,wave
from pathlib import Path
import numpy as np
from video_engine.voice_gain import apply_voice_envelope
from video_engine.story_voice import write_dialogue_track
from video_engine.story_continuity import Scene,Dialogue,compile_story
from video_engine.storyboard import Shot

class VoiceFadeTests(unittest.TestCase):
    def test_split_chunks_equivalent(self):
        pcm=np.full(20,1000,dtype="<i2").tobytes()
        full=apply_voice_envelope(pcm,1,offset=0,total_samples=20,fade_samples=4)
        a=apply_voice_envelope(pcm[:20],1,offset=0,total_samples=20,fade_samples=4)
        b=apply_voice_envelope(pcm[20:],1,offset=10,total_samples=20,fade_samples=4)
        self.assertEqual(full,a+b)
        data=np.frombuffer(full,dtype="<i2");self.assertEqual((data[0],data[-1],data[4]),(0,0,1000))
    def test_actual_cue_edges(self):
        s=compile_story(["A"],[Scene(Shot("voice",1),("A",),dialogue=(Dialogue("A","안녕",.25,.5),))])
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);p=d/"voice.wav";o=d/"track.wav"
            with wave.open(str(p),"wb") as f:
                f.setparams((1,2,8000,0,"NONE","not compressed"));f.writeframes(np.full(1000,1000,dtype="<i2").tobytes())
            r=write_dialogue_track(s,{0:p},o,sample_rate=8000,voice_fade_ms=10)
            self.assertEqual((r.total_samples,r.voiced_samples),(8000,1000))
            with wave.open(str(o),"rb") as f:data=np.frombuffer(f.readframes(8000),dtype="<i2")
            self.assertEqual((data[2000],data[2080],data[2999]),(0,1000,0))

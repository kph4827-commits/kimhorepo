import unittest,tempfile,wave
from pathlib import Path
import numpy as np
from video_engine.voice_gain import apply_voice_envelope
from video_engine.story_voice import write_dialogue_track
from video_engine.story_continuity import Scene,Dialogue,compile_story
from video_engine.storyboard import Shot
class ReleaseTests(unittest.TestCase):
    def test_independent_edges(self):
        pcm=np.full(20,1000,dtype="<i2").tobytes()
        result=apply_voice_envelope(pcm,1,offset=0,total_samples=20,fade_samples=2,release_samples=5)
        x=np.frombuffer(result,dtype="<i2")
        self.assertEqual([int(x[i]) for i in (0,1,2,14,15,18,19)],[0,500,1000,1000,800,200,0])
        y=apply_voice_envelope(pcm,1,offset=0,total_samples=20,fade_samples=0,release_samples=5)
        self.assertEqual(np.frombuffer(y,dtype="<i2")[0],1000)
    def test_voice_track_release(self):
        s=compile_story(["A"],[Scene(Shot("voice",1),("A",),dialogue=(Dialogue("A","안녕",.25,.5),))])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"in.wav";o=Path(d)/"out.wav"
            with wave.open(str(p),"wb") as f:f.setparams((1,2,8000,0,"NONE","not compressed"));f.writeframes(np.full(1000,1000,dtype="<i2").tobytes())
            write_dialogue_track(s,{0:p},o,sample_rate=8000,voice_fade_ms=5,voice_release_ms=20,resample=True)
            with wave.open(str(o),"rb") as f:x=np.frombuffer(f.readframes(8000),dtype="<i2")
            self.assertEqual([int(x[i]) for i in (2000,2040,2839,2919,2999)],[0,1000,1000,500,0])

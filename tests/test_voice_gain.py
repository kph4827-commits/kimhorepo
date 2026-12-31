import unittest,tempfile,wave
from pathlib import Path
import numpy as np
from video_engine.story_continuity import Scene,Dialogue,compile_story
from video_engine.storyboard import Shot
from video_engine.story_voice import write_dialogue_track

class VoiceGainTests(unittest.TestCase):
    def test_gain_and_silence(self):
        s=compile_story(["A"],[Scene(Shot("voice",1),("A",),dialogue=(Dialogue("A","안녕",.25,.5),Dialogue("A","또 봐",.75,1)))])
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);a=d/"a.wav";b=d/"b.wav";out=d/"out.wav"
            for path,amp in [(a,1000),(b,0)]:
                with wave.open(str(path),"wb") as f:
                    f.setparams((1,2,8000,0,"NONE","not compressed"))
                    f.writeframes(np.full(1000,amp,dtype="<i2").tobytes())
            r=write_dialogue_track(s,{0:a,1:b},out,sample_rate=8000,target_rms_dbfs=-20,max_gain_db=12)
            self.assertAlmostEqual(r.gains[0],3.2767,places=4);self.assertEqual(r.gains[1],1)
            with wave.open(str(out),"rb") as f:data=np.frombuffer(f.readframes(8000),dtype="<i2")
            self.assertEqual(data[:2000].max(),0);self.assertTrue((data[2000:3000]==3277).all());self.assertEqual(data[6000:].max(),0)
    def test_peak_limit(self):
        from video_engine.voice_gain import voice_gain
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"clip.wav"
            with wave.open(str(p),"wb") as f:
                f.setparams((1,2,8000,0,"NONE","not compressed"))
                f.writeframes(np.array([32000]+[0]*99,dtype="<i2").tobytes())
            with wave.open(str(p),"rb") as f:g=voice_gain(f,100,target_rms_dbfs=-10,peak_dbfs=-1)
            self.assertLess(g,1)

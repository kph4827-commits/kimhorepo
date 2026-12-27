import unittest,tempfile,wave
from pathlib import Path
import numpy as np
from video_engine.story_voice import write_dialogue_track
from video_engine.story_continuity import Scene,Dialogue,compile_story
from video_engine.storyboard import Shot
class CueFadesTests(unittest.TestCase):
    def story(self):
        return compile_story(["A"],[Scene(Shot("voice",1),("A",),dialogue=(Dialogue("A","안녕",0,.25),Dialogue("A","다음",.5,.75)))])
    def test_different_cue_edges(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"in.wav";o=Path(d)/"o.wav"
            with wave.open(str(p),"wb") as f:f.setparams((1,2,8000,0,"NONE","not compressed"));f.writeframes(np.full(1000,1000,dtype="<i2").tobytes())
            write_dialogue_track(self.story(),{0:p,1:p},o,sample_rate=8000,resample=True,cue_fades={0:(5,0),1:(0,20)})
            with wave.open(str(o),"rb") as f:x=np.frombuffer(f.readframes(8000),dtype="<i2")
            self.assertEqual([int(x[i]) for i in (0,20,999,4000,4919,4999)],[0,500,1000,1000,500,0])
    def test_invalid_mapping(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out"
            for overrides in ({2:(0,5)},{0:(-1,5)},{0:(1,)},{True:(1,5)}):
                with self.assertRaises(ValueError):write_dialogue_track(self.story(),{},p,cue_fades=overrides)
            self.assertFalse(p.exists())

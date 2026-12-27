import unittest,tempfile,wave
from pathlib import Path
import numpy as np
import test_cue_fades
from video_engine.story_voice import write_dialogue_track
class CueGainManifestTests(unittest.TestCase):
    def test_caps_and_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"in.wav";o=Path(d)/"out.wav"
            with wave.open(str(p),"wb") as f:f.setparams((1,2,8000,0,"NONE","not compressed"));f.writeframes(np.full(1000,1000,dtype="<i2").tobytes())
            s=test_cue_fades.CueFadesTests().story()
            r=write_dialogue_track(s,{0:p,1:p},o,sample_rate=8000,resample=True,target_rms_dbfs=-10,max_gain_db=12,cue_gain_caps_db={0:0,1:6},cue_fades={1:(5,20)})
            self.assertEqual(r.gains[0],1);self.assertAlmostEqual(r.gains[1],10**.3)
            self.assertEqual((r.cues[1].start_sample,r.cues[1].end_sample,r.cues[1].attack_samples,r.cues[1].release_samples),(4000,5000,40,160))
            with wave.open(str(o),"rb") as f:x=np.frombuffer(f.readframes(8000),dtype="<i2")
            self.assertEqual([int(x[i]) for i in (0,4040,4999)],[1000,1995,0])
    def test_invalid_cap(self):
        s=test_cue_fades.CueFadesTests().story()
        with tempfile.TemporaryDirectory() as d:
            for caps in ({2:3},{0:float("nan")},{0:-1}):
                with self.assertRaises(ValueError):write_dialogue_track(s,{},Path(d)/"out",cue_gain_caps_db=caps)

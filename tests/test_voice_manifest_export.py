import unittest,tempfile,wave,json
from pathlib import Path
import numpy as np
import test_cue_fades
from video_engine.story_voice import write_dialogue_track,write_voice_manifest
class VoiceManifestTests(unittest.TestCase):
    def test_target_and_sanitized_export(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"private_voice.wav";o=Path(d)/"out.wav";j=Path(d)/"out.json"
            with wave.open(str(p),"wb") as f:f.setparams((1,2,8000,0,"NONE","not compressed"));f.writeframes(np.full(1000,1000,dtype="<i2").tobytes())
            r=write_dialogue_track(test_cue_fades.CueFadesTests().story(),{0:p,1:p},o,sample_rate=8000,resample=True,cue_target_rms_dbfs={0:-20,1:-40})
            self.assertGreater(r.gains[0],1);self.assertLess(r.gains[1],1)
            m=write_voice_manifest(r,j);self.assertEqual(m,json.loads(j.read_text()));self.assertEqual(m["cues"][1]["target_rms_dbfs"],-40);self.assertNotIn("private_voice",j.read_text())
    def test_invalid_target(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):write_dialogue_track(test_cue_fades.CueFadesTests().story(),{},Path(d)/"out",cue_target_rms_dbfs={1:5})

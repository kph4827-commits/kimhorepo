import unittest,tempfile,wave
from pathlib import Path
from math import log10
from PIL import Image
import numpy as np
import test_cue_fades
from video_engine.story_voice import write_dialogue_track
from video_engine.story_movie import export_story_movie
class VoiceOutputLevelTests(unittest.TestCase):
    def test_post_fade_levels_and_result(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"in.wav";o=Path(d)/"out.wav"
            with wave.open(str(p),"wb") as f:f.setparams((1,2,8000,0,"NONE","not compressed"));f.writeframes(np.full(1000,1000,dtype="<i2").tobytes())
            s=test_cue_fades.CueFadesTests().story();r=write_dialogue_track(s,{0:p,1:p},o,sample_rate=8000,measure_output_levels=True,cue_fades={0:(10,10)})
            with wave.open(str(o),"rb") as f:x=np.frombuffer(f.readframes(8000),dtype="<i2").astype(float)
            self.assertTrue(r.output_levels_measured);self.assertAlmostEqual(r.cues[0].output_rms_dbfs,20*log10(np.sqrt(np.mean(x[:1000]**2))/32768))
            self.assertAlmostEqual(r.cues[0].output_peak_dbfs,20*log10(1000/32768))
            v=export_story_movie(s,{"voice":lambda t,w,h:Image.new("RGBA",(w,h),"black")},Path(d)/"out.mp4",width=16,height=16,fps=4,dialogue_audio={0:p,1:p},audio_sample_rate=8000,dialogue_measure_output_levels=True)
            self.assertEqual(v.frames,4);self.assertTrue(v.voice_track.output_levels_measured)
    def test_silent(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"in.wav"
            with wave.open(str(p),"wb") as f:f.setparams((1,2,8000,0,"NONE","not compressed"));f.writeframes(bytes(2000))
            r=write_dialogue_track(test_cue_fades.CueFadesTests().story(),{0:p,1:p},Path(d)/"out.wav",sample_rate=8000,measure_output_levels=True)
            self.assertTrue(r.output_levels_measured);self.assertIsNone(r.cues[0].output_peak_dbfs);self.assertIsNone(r.cues[0].output_rms_dbfs)

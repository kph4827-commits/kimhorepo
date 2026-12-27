import unittest,tempfile,wave
from pathlib import Path
from dataclasses import replace
from PIL import Image
import numpy as np
import test_cue_fades
from video_engine.story_movie import export_story_movie
from video_engine.story_audio_quality import inspect_story_audio_levels
class StoryAudioQualityTests(unittest.TestCase):
    def test_aac_levels(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"in.wav";silence=Path(d)/"silence.wav";out=Path(d)/"out.mp4"
            sound=(np.sin(np.arange(1000)*2*np.pi*440/8000)*3000).astype("<i2")
            for path,data in [(p,sound.tobytes()),(silence,bytes(2000))]:
                with wave.open(str(path),"wb") as f:f.setparams((1,2,8000,0,"NONE","not compressed"));f.writeframes(data)
            story=test_cue_fades.CueFadesTests().story()
            result=export_story_movie(story,{"voice":lambda t,w,h:Image.new("RGBA",(w,h),"black")},out,width=16,height=16,fps=4,dialogue_audio={0:p,1:silence},audio_sample_rate=8000,dialogue_measure_output_levels=True)
            track=result.voice_track;report=inspect_story_audio_levels(out,track)
            print("AAC",report)
            self.assertTrue(report["passed"])
            bad=replace(track,cues=(replace(track.cues[0],output_rms_dbfs=-50),track.cues[1]))
            self.assertFalse(inspect_story_audio_levels(out,bad)["passed"])
            with self.assertRaises(ValueError):inspect_story_audio_levels(out,replace(track,output_levels_measured=False))

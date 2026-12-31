import tempfile,unittest,wave
from pathlib import Path
from PIL import Image
import numpy as np
import test_cue_fades
from video_engine.story_voice import VoiceTrackResult
from video_engine.story_movie import export_story_movie
from video_engine.story_audio_quality import story_audio_timing_report,inspect_story_audio_quality
class StoryAudioTimingTests(unittest.TestCase):
    def test_boundary_cases(self):
        t=VoiceTrackResult(8000,8000,1,1000)
        good={"start_time":"0.0","duration":"1.0"}
        self.assertTrue(story_audio_timing_report(good,t,8000)["passed"])
        r=story_audio_timing_report({"start_time":".2","duration":".5"},t,4000)
        self.assertEqual(set(r["reasons"]),{"audio_start_offset","audio_duration_difference","decoded_audio_shortfall"})
        self.assertFalse(story_audio_timing_report(None,t,None)["passed"])
    def test_actual_aac_explicit_duration(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"in.wav";out=root/"video.mp4"
            x=(np.sin(np.arange(1000)*2*np.pi*440/8000)*3000).astype("<i2")
            with wave.open(str(p),"wb") as f:f.setparams((1,2,8000,0,"NONE","not compressed"));f.writeframes(x.tobytes())
            result=export_story_movie(test_cue_fades.CueFadesTests().story(),{"voice":lambda t,w,h:Image.new("RGBA",(w,h),"black")},out,width=16,height=16,fps=4,dialogue_audio={0:p,1:p},audio_sample_rate=8000,dialogue_measure_output_levels=True)
            r=inspect_story_audio_quality(out,result.voice_track)
            self.assertTrue(r["levels"]["passed"])
            self.assertTrue(r["passed"]);self.assertAlmostEqual(r["timing"]["duration_delta_ms"],0.,places=4);self.assertEqual(r["timing"]["decoded_shortfall_ms"],0.)
            strict=inspect_story_audio_quality(out,result.voice_track,timing_options={"max_decoded_shortfall_ms":0})
            self.assertTrue(strict["passed"])
            print("AUDIO_TIMING",r["timing"],r["levels"]["passed"])

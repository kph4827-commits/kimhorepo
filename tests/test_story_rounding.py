import tempfile,unittest,wave
from pathlib import Path
from PIL import Image
import numpy as np
from video_engine.story_continuity import Scene,Dialogue,compile_story
from video_engine.storyboard import Shot
from video_engine.story_movie import export_story_movie
from video_engine.story_audio_quality import inspect_story_movie_audio_quality
class StoryRoundingTests(unittest.TestCase):
    def test_tail_cue_two_rates(self):
        story=compile_story(["A"],[Scene(Shot("last",1.1),("A",),dialogue=(Dialogue("A","tail",.85,1.1),))])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for rate,fps in [(8000,4),(16000,7)]:
                p=root/"in.wav";out=root/"out.mp4";tone=(np.sin(np.arange(round(rate*.24))*2*np.pi*440/rate)*3000).astype("<i2")
                with wave.open(str(p),"wb") as f:f.setparams((1,2,rate,0,"NONE","not compressed"));f.writeframes(tone.tobytes())
                result=export_story_movie(story,{"last":lambda t,w,h:Image.new("RGBA",(w,h),"black")},out,width=16,height=16,fps=fps,dialogue_audio={0:p},audio_sample_rate=rate,dialogue_measure_output_levels=True)
                r=inspect_story_movie_audio_quality(out,result)
                self.assertAlmostEqual(result.playback_duration_seconds,result.frames/fps)
                self.assertTrue(r["passed"],r);self.assertEqual(r["timing"]["decoded_shortfall_ms"],0)
                print("STORY_ROUNDING",rate,fps,result.frames,r["timing"],r["levels"]["cues"][0]["rms_delta_db"])

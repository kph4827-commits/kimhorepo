import tempfile,unittest,wave
from pathlib import Path
from PIL import Image
import numpy as np
from video_engine.story_continuity import Scene,Dialogue,compile_story
from video_engine.storyboard import Shot
from video_engine.story_movie import export_story_movie
from video_engine.story_audio_quality import inspect_story_movie_audio_quality
class CombinedStoryQualityTests(unittest.TestCase):
    def test_real_pass_and_inconclusive(self):
        story=compile_story(["A"],[Scene(Shot("last",1.1),("A",),dialogue=(Dialogue("A","tail",.85,1.1),))])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"a.wav";out=root/"v.mp4";rate=16000
            tone=(np.sin(np.arange(3800)*2*np.pi*440/rate)*3000).astype("<i2")
            with wave.open(str(p),"wb") as f:f.setparams((1,2,rate,0,"NONE","not compressed"));f.writeframes(tone.tobytes())
            result=export_story_movie(story,{"last":lambda t,w,h:Image.new("RGBA",(w,h),"black")},out,width=16,height=16,fps=30000/1001,dialogue_audio={0:p},audio_sample_rate=rate,dialogue_measure_output_levels=True)
            q=inspect_story_movie_audio_quality(out,result,packet_options={});self.assertTrue(q["passed"]);self.assertEqual(q["status"],"pass")
            limited=inspect_story_movie_audio_quality(out,result,packet_options={"max_packets":10})
            self.assertEqual(limited["status"],"inconclusive");self.assertFalse(limited["passed"]);self.assertTrue(limited["levels"]["passed"])
            print("STORY_COMBINED",q["status"],limited["status"])

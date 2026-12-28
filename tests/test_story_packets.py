import tempfile,unittest,wave
from pathlib import Path
from PIL import Image
import numpy as np
from video_engine.story_continuity import Scene,Dialogue,compile_story
from video_engine.storyboard import Shot
from video_engine.story_movie import export_story_movie
from video_engine.story_audio_quality import inspect_story_movie_audio_quality
from video_engine.story_packet_quality import inspect_story_packets,packet_coverage
class StoryPacketTests(unittest.TestCase):
    def test_fractional_fps_real(self):
        story=compile_story(["A"],[Scene(Shot("last",1.1),("A",),dialogue=(Dialogue("A","tail",.85,1.1),))])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"in.wav";out=root/"v.mp4";rate=16000
            tone=(np.sin(np.arange(3800)*2*np.pi*440/rate)*3000).astype("<i2")
            with wave.open(str(p),"wb") as f:f.setparams((1,2,rate,0,"NONE","not compressed"));f.writeframes(tone.tobytes())
            result=export_story_movie(story,{"last":lambda t,w,h:Image.new("RGBA",(w,h),"black")},out,width=16,height=16,fps=30000/1001,dialogue_audio={0:p},audio_sample_rate=rate,dialogue_measure_output_levels=True)
            r=inspect_story_packets(out);self.assertTrue(r["passed"],r)
            self.assertTrue(inspect_story_movie_audio_quality(out,result)["passed"])
            try:limited=inspect_story_packets(out,max_packets=10)
            except ValueError:limited={"passed":False}
            self.assertFalse(limited["passed"])
            self.assertEqual(result.frames,33)
            print("PACKET_COVERAGE",r)
    def test_gap_and_padding(self):
        stream={"start_time":"0","duration":"1"}
        packets=[{"pts_time":".7","duration_time":".4"},{"pts_time":"-.1","duration_time":".5"}]
        r=packet_coverage(packets,stream)
        self.assertFalse(r["passed"]);self.assertIn("packet_gap",r["reasons"])
        self.assertAlmostEqual(r["leading_padding_ms"],100);self.assertAlmostEqual(r["trailing_padding_ms"],100)

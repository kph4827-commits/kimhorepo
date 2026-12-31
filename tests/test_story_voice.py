import tempfile,unittest,wave,shutil
from pathlib import Path
from PIL import Image
from video_engine.story_continuity import Scene,Dialogue,compile_story
from video_engine.storyboard import Shot
from video_engine.story_voice import write_dialogue_track
from video_engine.story_movie import export_story_movie

class StoryVoiceTests(unittest.TestCase):
    def story(self):
        return compile_story(["A"],[Scene(Shot("voice",1),("A",),dialogue=(Dialogue("A","안녕",.25,.5),Dialogue("A","또 봐",.75,1)))])
    def fixture(self,p,n):
        with wave.open(str(p),"wb") as f:
            f.setparams((1,2,8000,0,"NONE","not compressed"));f.writeframes(b"\x01\x00"*n)
    def test_exact_pcm_and_silence(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);a=d/"a.wav";b=d/"b.wav";out=d/"out.wav"
            self.fixture(a,1000);self.fixture(b,1000)
            r=write_dialogue_track(self.story(),{0:a,1:b},out,sample_rate=8000)
            self.assertEqual((r.total_samples,r.voiced_samples),(8000,2000))
            with wave.open(str(out),"rb") as f:
                data=f.readframes(8000)
            self.assertEqual(data[:4000],bytes(4000));self.assertEqual(data[4000:6000],b"\x01\x00"*1000)
            self.assertEqual(data[12000:14000],b"\x01\x00"*1000)
    def test_too_long_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);a=d/"a.wav";out=d/"out.wav";out.write_bytes(b"old")
            self.fixture(a,2001)
            for clips in ({0:a},{0:a,1:a}):
                with self.assertRaises(ValueError):write_dialogue_track(self.story(),clips,out,sample_rate=8000)
            self.assertEqual(out.read_bytes(),b"old")
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_movie_mux(self):
        import json,subprocess
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);a=d/"a.wav";out=d/"out.mp4";self.fixture(a,1000)
            r=export_story_movie(self.story(),{"voice":lambda t,w,h:Image.new("RGB",(w,h),"blue")},out,width=32,height=32,fps=4,
                dialogue_audio={0:a,1:a},audio_sample_rate=8000)
            meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","stream=codec_type","-of","json",str(out)]))
            self.assertEqual(r.frames,4);self.assertEqual({s["codec_type"] for s in meta["streams"]},{"video","audio"})
    def test_source_destination_collision(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"voice.wav";self.fixture(p,1000)
            original=p.read_bytes()
            with self.assertRaisesRegex(ValueError,"Voice source equals movie destination"):
                export_story_movie(self.story(),{"voice":lambda t,w,h:Image.new("RGB",(w,h),"blue")},p,width=32,height=32,fps=4,dialogue_audio={0:p,1:p},audio_sample_rate=8000)
            self.assertEqual(p.read_bytes(),original)

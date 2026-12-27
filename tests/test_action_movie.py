import shutil,tempfile,unittest,subprocess,json
from pathlib import Path
from video_engine.action_movie import make_action_movie

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class ActionMovieTests(unittest.TestCase):
    def test_audio_video(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"action.mp4"
            self.assertEqual(make_action_movie(p,1,4,160,90),4)
            result=subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(p)])
            self.assertEqual({s["codec_type"] for s in json.loads(result)["streams"]},{"video","audio"})

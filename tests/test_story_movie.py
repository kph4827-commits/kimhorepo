import unittest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine.branch_plot import generate_branch_plot
from video_engine.story_movie import export_story_movie

class StoryMovieTests(unittest.TestCase):
    def story(self):
        b=generate_branch_plot("action",protagonist="Mira",ally="Ren",setting="island",goal="find compass",obstacle="map",
            alternative_outcome="Try a new path",duration=2)
        return b.graph.resolve(b.characters,["reframe"],b.initial_facts).compiled
    def test_selected_route_and_local_times(self):
        story=self.story();calls=[]
        def renderer(name):
            def draw(t,w,h):
                calls.append((name,t));return Image.new("RGB",(w,h),"navy")
            return draw
        registry={s.name:renderer(s.name) for s in story.shots}
        with patch("video_engine.story_movie.encode_mp4",side_effect=lambda frames,*a:len(list(frames))):
            r=export_story_movie(story,registry,"unused",width=32,height=32,fps=10)
        self.assertEqual(r.frames,20)
        self.assertTrue(all(n>0 for _,n in r.shots))
        self.assertIn("alternative_resolution",[name for name,t in calls])
        self.assertTrue(all(t>=0 for _,t in calls))
    def test_missing_renderer(self):
        with self.assertRaisesRegex(ValueError,"Missing renderer"):
            export_story_movie(self.story(),{},"unused",width=32,height=32,fps=10)
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_real_video(self):
        story=self.story()
        registry={s.name:lambda t,w,h:Image.new("RGB",(w,h),"orange") for s in story.shots}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"story.mp4"
            self.assertEqual(export_story_movie(story,registry,p,width=32,height=32,fps=10).frames,20)
            self.assertGreater(p.stat().st_size,0)

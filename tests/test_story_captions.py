import tempfile,unittest
from pathlib import Path
from video_engine.story_continuity import Scene,Dialogue,compile_story
from video_engine.storyboard import Shot
from video_engine.story_graph import StoryNode,StoryGraph
from video_engine.story_captions import story_captions,to_srt,export_srt

class CaptionTests(unittest.TestCase):
    def test_compiled_route(self):
        graph=StoryGraph([StoryNode("a",Scene(Shot("opening",1.5),("A",)),(("left","b"),("right","c"))),
            StoryNode("b",Scene(Shot("left",2),("A",),dialogue=(Dialogue("A","안녕"),Dialogue("A","더 긴 대사")))),
            StoryNode("c",Scene(Shot("right",2),("A",),dialogue=(Dialogue("A","other"),)))],"a")
        route=graph.resolve(["A"],["left"])
        cues=story_captions(route.compiled)
        self.assertEqual(len(cues),2);self.assertEqual(cues[0].start_ms,1500)
        self.assertEqual(cues[-1].end_ms,3500);self.assertEqual(cues[0].end_ms,cues[1].start_ms)
        self.assertNotIn("other",to_srt(route.compiled))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out.srt"
            self.assertEqual(export_srt(route.compiled,p),2)
            self.assertIn("00:00:01,500",p.read_text(encoding="utf-8"))
    def test_short_scene(self):
        story=compile_story(["A"],[Scene(Shot("a",.001),("A",),dialogue=(Dialogue("A","x"),Dialogue("A","y")))])
        with self.assertRaises(ValueError):story_captions(story)
    def test_silent(self):
        story=compile_story(["A"],[Scene(Shot("a",1),("A",))])
        self.assertEqual(to_srt(story),"")

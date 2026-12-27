import unittest
from video_engine.story_continuity import Scene,Dialogue,compile_story
from video_engine.storyboard import Shot
from video_engine.story_captions import story_captions,to_srt

class ExplicitDialogueTests(unittest.TestCase):
    def story(self,lines):
        return compile_story(["A"],[Scene(Shot("silent",1.5),("A",)),
            Scene(Shot("voice",2),("A",),dialogue=tuple(lines))])
    def test_exact_and_silence(self):
        s=self.story([Dialogue("A","안녕",.2,.7),Dialogue("A","또 봐",1.1,1.8)])
        r=story_captions(s)
        self.assertEqual([(c.start_ms,c.end_ms) for c in r],[(1700,2200),(2600,3300)])
        self.assertIn("00:00:01,700 --> 00:00:02,200",to_srt(s))
    def test_reject_invalid(self):
        for lines in ([Dialogue("A","a",0,.5),Dialogue("A","b")],
                      [Dialogue("A","a",0,1),Dialogue("A","b",.5,1.5)],
                      [Dialogue("A","a",0,2.1)],
                      [Dialogue("A","a",None,.5)]):
            with self.assertRaises(ValueError):self.story(lines)
    def test_millisecond_collision(self):
        s=self.story([Dialogue("A","a",0,.0001)])
        with self.assertRaises(ValueError):story_captions(s)

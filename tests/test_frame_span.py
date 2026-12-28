import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class FrameSpan(unittest.TestCase):
    def test_span(self):
        timeline=ShotTimeline([Shot("a",.25),Shot("b",.25),Shot("c",.25)])
        index=FrameTimeline(timeline)
        frames=list(timeline.iter_frames())
        self.assertEqual(list(index.iter_span(5,14)),frames[5:14])
        self.assertEqual(list(index.iter_span(18,18)),[])
        self.assertEqual(list(index.iter_span(17,18)),frames[17:])
        for a,b in ((-1,2),(4,3),(0,19),(True,4)):
            with self.assertRaises(ValueError):list(index.iter_span(a,b))

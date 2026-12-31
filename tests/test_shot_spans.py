import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class ShotSpans(unittest.TestCase):
    def test_clipped_spans(self):
        shots=[Shot("a",.25),Shot("b",.25),Shot("c",.25)]
        idx=FrameTimeline(ShotTimeline(shots))
        self.assertEqual(list(idx.iter_shot_spans(5,14)),[(shots[0],5,6,5),(shots[1],6,12,0),(shots[2],12,14,0)])
        self.assertEqual(list(idx.iter_shot_spans(18,18)),[])
        with self.assertRaises(ValueError):list(idx.iter_shot_spans(0,19))
        self.assertEqual(len(list(idx.iter_shot_spans(0,18))),3)

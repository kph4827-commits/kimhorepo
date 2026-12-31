import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class TransitionBoundaries(unittest.TestCase):
    def test_half_open_and_clipping(self):
        idx=FrameTimeline(ShotTimeline([Shot("a",.25),Shot("b",.25,"orbit","fade"),Shot("c",.25,"wide","wipe")]))
        self.assertEqual(list(idx.iter_transition_boundaries(0,18)),[(6,"fade","b"),(12,"wipe","c")])
        self.assertEqual(list(idx.iter_transition_boundaries(7,12)),[])
        self.assertEqual(list(idx.iter_transition_boundaries(6,18,camera_names=["orbit"])),[(6,"fade","b")])
        self.assertEqual(list(idx.iter_transition_boundaries(0,18,shot_names=["a"],transition_names=["fade"])),[])
    def test_invalid_filter(self):
        idx=FrameTimeline(ShotTimeline([Shot("a",1)]))
        with self.assertRaises(ValueError):list(idx.iter_transition_boundaries(0,24,transition_names=["missing"]))

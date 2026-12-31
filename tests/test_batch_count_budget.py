import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class BatchCountBudget(unittest.TestCase):
    def test_preflight(self):
        idx=FrameTimeline(ShotTimeline([Shot("a",.25),Shot("b",.25)]))
        with self.assertRaisesRegex(ValueError,"count limit exceeded"):next(idx.iter_batches(0,12,max_frames=4,max_batches=3))
        self.assertEqual(len(list(idx.iter_batches(0,12,max_frames=4,min_frames=2,max_batches=4))),4)
        with self.assertRaises(ValueError):list(idx.iter_batches(0,12,max_batches=True))

import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class FrameBatches(unittest.TestCase):
    def test_split_exact(self):
        a,b=Shot("a",.25),Shot("b",.25)
        idx=FrameTimeline(ShotTimeline([a,b]))
        self.assertEqual(list(idx.iter_batches(2,11,max_frames=3)),[(a,2,5,2),(a,5,6,5),(b,6,9,0),(b,9,11,3)])
        self.assertEqual(list(idx.iter_batches(12,12)),[])
        with self.assertRaises(ValueError):list(idx.iter_batches(0,12,max_frames=True))

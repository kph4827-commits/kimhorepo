import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class BatchMinimum(unittest.TestCase):
    def test_tail_and_preflight(self):
        a,b=Shot("a",25/24),Shot("b",1/24);idx=FrameTimeline(ShotTimeline([a,b]))
        self.assertEqual(list(idx.iter_batches(0,25,max_frames=24,min_frames=2)),[(a,0,23,0),(a,23,25,23)])
        with self.assertRaisesRegex(ValueError,"batch bounds"):next(idx.iter_batches(0,26,max_frames=24,min_frames=2))
        self.assertEqual(list(idx.iter_batches(0,25,max_frames=24)),[(a,0,24,0),(a,24,25,24)])
        self.assertEqual(list(idx.iter_batches(0,0,min_frames=2)),[])

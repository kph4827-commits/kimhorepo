import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class SparseSelection(unittest.TestCase):
    def test_sparse_duplicates_and_stride(self):
        shots=[Shot("target" if i in (2,510) else str(i),.25) for i in range(512)]
        idx=FrameTimeline(ShotTimeline(shots))
        class Counted(tuple):
            reads=0
            def __getitem__(self,key):
                self.reads+=1;return super().__getitem__(key)
        idx.ranges=Counted(idx.ranges)
        spans=list(idx.iter_shot_spans(0,idx.frame_count,shot_names=["target"]))
        self.assertEqual([x[1] for x in spans],[12,3060]);self.assertEqual(idx.ranges.reads,2)
        actual=list(idx.iter_span(1,idx.frame_count,step=4,shot_names=["target"]))
        self.assertEqual([x[1] for x in actual],[13,17,3061,3065])
        self.assertEqual(list(idx.iter_shot_spans(18,30,shot_names=["target"])),[])

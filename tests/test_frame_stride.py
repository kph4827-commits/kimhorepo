import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class FrameStride(unittest.TestCase):
    def test_across_boundaries(self):
        idx=FrameTimeline(ShotTimeline([Shot("a",.25),Shot("b",.25),Shot("c",.25)]))
        whole=list(idx.iter_span(0,18))
        for step in (1,2,4,7,1000):
            self.assertEqual(list(idx.iter_span(3,17,step=step)),whole[3:17:step])
        self.assertEqual(list(idx.iter_span(18,18,step=2)),[])
        with self.assertRaises(ValueError):list(idx.iter_span(0,18,step=0))

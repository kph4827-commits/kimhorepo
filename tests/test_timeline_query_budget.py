import unittest
from video_engine.storyboard import Shot,ShotTimeline
class TimelineQueryBudget(unittest.TestCase):
    def test_sparse_tail(self):
        class CountingEnds(tuple):
            reads=0
            def __getitem__(self,key):
                self.reads+=1
                return super().__getitem__(key)
        timeline=ShotTimeline([Shot(str(i),1) for i in range(512)])
        timeline.ends=CountingEnds(timeline.ends)
        self.assertEqual(next(timeline.iter_at([510.5]))[0].name,"510")
        self.assertLess(timeline.ends.reads,20);print("TAIL_BOUNDARY_READS",timeline.ends.reads)
        it=timeline.iter_at([510,511],max_queries=1);self.assertEqual(next(it)[0].name,"510")
        with self.assertRaisesRegex(ValueError,"query budget"):next(it)

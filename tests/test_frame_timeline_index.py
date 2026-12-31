import unittest
from video_engine.storyboard import Shot,ShotTimeline
class FrameTimelineIndex(unittest.TestCase):
    def test_random_lookup_matches_stream(self):
        t=ShotTimeline([Shot("a",.07),Shot("b",.09),Shot("c",.08)])
        index=t.frame_index()
        rows=list(t.iter_frames())
        for shot,i,local in reversed(rows):self.assertEqual(index.at(i),(shot,local))
        self.assertEqual(index.frame_count,len(rows));self.assertEqual(index.at(len(rows)),(None,0))
        with self.assertRaises(ValueError):index.at(True)
        with self.assertRaises(ValueError):t.frame_index(max_frames=1)

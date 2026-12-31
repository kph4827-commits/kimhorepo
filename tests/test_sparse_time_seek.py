import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class SparseTimeSeek(unittest.TestCase):
    def test_jump_and_side_camera(self):
        class Counted(tuple):
            reads=0
            def __getitem__(self,k):self.reads+=1;return super().__getitem__(k)
        t=ShotTimeline([Shot(str(i),1,camera="side_profile" if i==510 else "wide") for i in range(512)])
        expected=[t.at(x) for x in [0,510.5,511,512]]
        t.ends=Counted(t.ends);self.assertEqual(list(t.iter_at([0,510.5,511,512])),expected)
        self.assertLess(t.ends.reads,40)
        idx=FrameTimeline(t);r=idx.summarize_render_jobs(0,idx.frame_count,camera_names=["side_profile"])
        self.assertEqual(r["camera_frames"],{"side_profile":24})

import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class RenderJobSummary(unittest.TestCase):
    def test_summary_and_filter(self):
        idx=FrameTimeline(ShotTimeline([Shot("a",.25),Shot("b",.25,camera="medium"),Shot("c",.25)]))
        self.assertEqual(idx.summarize_render_jobs(0,18,max_frames=4),dict(jobs=6,frames=18,camera_frames={"wide":12,"medium":6},fps=24))
        self.assertEqual(idx.summarize_render_jobs(0,18,shot_names=["b"]),dict(jobs=1,frames=6,camera_frames={"medium":6},fps=24))
        with self.assertRaises(ValueError):idx.summarize_render_jobs(0,18,max_jobs=1)

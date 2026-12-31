import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class SelectedFrameBudget(unittest.TestCase):
    def test_selected_budget(self):
        idx=FrameTimeline(ShotTimeline([Shot("a",.25),Shot("b",.25)]))
        with self.assertRaisesRegex(ValueError,"Total frame budget exceeded"):next(idx.iter_render_jobs(0,12,max_total_frames=6))
        self.assertEqual(idx.summarize_render_jobs(0,12,shot_names=["b"],max_total_frames=6)["frames"],6)
        with self.assertRaises(ValueError):list(idx.iter_render_jobs(0,12,max_total_frames=True))

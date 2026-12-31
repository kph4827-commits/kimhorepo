import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class SelectedRenderJobs(unittest.TestCase):
    def test_filter_before_budget(self):
        idx=FrameTimeline(ShotTimeline([Shot("a",.25),Shot("b",.25),Shot("c",.25)]))
        jobs=list(idx.iter_render_jobs(0,18,shot_names=["b"],max_jobs=1))
        self.assertEqual([(j["shot_name"],j["start_frame"],j["end_frame_exclusive"]) for j in jobs],[("b",6,12)])
        with self.assertRaises(ValueError):list(idx.iter_render_jobs(0,18,shot_names=["unknown"]))
        self.assertEqual(list(idx.iter_render_jobs(0,6,shot_names=["b"])),[])

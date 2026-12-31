import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class DirectRenderJobs(unittest.TestCase):
    def test_jobs(self):
        idx=FrameTimeline(ShotTimeline([Shot("a",25/24,camera="medium")]))
        jobs=list(idx.iter_render_jobs(0,25))
        self.assertEqual([(j["start_frame"],j["end_frame_exclusive"],j["frames"],j["camera"],j["fps"]) for j in jobs],[(0,23,23,"medium",24),(23,25,2,"medium",24)])
        with self.assertRaises(ValueError):next(idx.iter_render_jobs(0,25,max_jobs=1))
        with self.assertRaises(ValueError):next(idx.iter_render_jobs(0,25,min_frames=1))

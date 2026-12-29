import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class CameraSelection(unittest.TestCase):
    def test_combined_selection_and_override(self):
        idx=FrameTimeline(ShotTimeline([Shot("a",.25,camera="wide"),Shot("b",.25,camera="close"),Shot("a",.25,camera="close")]))
        jobs=list(idx.iter_render_jobs(0,18,camera_names=["close"],shot_names=["a"],camera_override="medium"))
        self.assertEqual([(j["start_frame"],j["camera"]) for j in jobs],[(12,"medium")])
        self.assertEqual(idx.summarize_render_jobs(0,18,camera_names=["close"])["frames"],12)
        self.assertEqual([v[1] for v in idx.iter_span(0,18,step=5,camera_names=["close"])],[10,15])
        self.assertEqual(list(idx.iter_shot_spans(0,18,camera_names=["tracking"])),[])
        with self.assertRaises(ValueError):list(idx.iter_render_jobs(0,18,camera_names=["invalid"]))

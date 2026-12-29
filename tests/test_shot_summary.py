import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class ShotSummary(unittest.TestCase):
    def test_selected_shot_totals(self):
        idx=FrameTimeline(ShotTimeline([Shot("a",.25),Shot("b",.25)]))
        r=idx.summarize_render_jobs(0,12,max_frames=4,include_shots=True,camera_override="wide")
        self.assertEqual(r["shot_frames"],{"a":6,"b":6});self.assertEqual(r["jobs"],4)
        self.assertNotIn("shot_frames",idx.summarize_render_jobs(0,12))
        self.assertEqual(idx.summarize_render_jobs(0,12,shot_names=["b"],include_shots=True)["shot_frames"],{"b":6})
        with self.assertRaises(ValueError):idx.summarize_render_jobs(0,12,shot_names=["c"])

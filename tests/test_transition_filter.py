import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class TransitionFilter(unittest.TestCase):
    def test_combine_filters(self):
        idx=FrameTimeline(ShotTimeline([Shot("a",.25,"orbit","fade"),Shot("b",.25,"wide","cut"),Shot("a",.25,"wide","fade")]))
        r=idx.summarize_render_jobs(0,18,transition_names=["fade"],camera_names=["orbit"],include_transitions=True)
        self.assertEqual((r["frames"],r["transition_frames"]),(6,{"fade":6}))
        self.assertEqual([j["start_frame"] for j in idx.iter_render_jobs(0,18,shot_names=["a"],transition_names=["fade"])],[0,12])
        self.assertEqual([f[1] for f in idx.iter_span(0,18,step=4,transition_names=["cut"])],[8])
        with self.assertRaises(ValueError):list(idx.iter_batches(0,18,transition_names=["invalid"]))

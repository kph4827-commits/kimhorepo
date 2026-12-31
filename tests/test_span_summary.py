import unittest
from unittest.mock import patch
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class SpanSummary(unittest.TestCase):
    def test_no_job_expansion(self):
        idx=FrameTimeline(ShotTimeline([Shot("a",1,transition="fade"),Shot("b",1,transition="wipe",camera="medium")]))
        jobs=list(idx.iter_render_jobs(0,48,max_frames=4))
        with patch.object(idx,"iter_render_jobs",side_effect=AssertionError("unneeded expansion")):
            r=idx.summarize_render_jobs(0,48,max_frames=4,include_shots=True,include_transitions=True)
        self.assertEqual(r["jobs"],len(jobs));self.assertEqual(r["transition_frames"],{"fade":24,"wipe":24});self.assertEqual(r["shot_frames"],{"a":24,"b":24})
        self.assertEqual(r["camera_frames"],{"wide":24,"medium":24})
        with self.assertRaises(ValueError):idx.summarize_render_jobs(0,48,max_frames=4,max_jobs=11)

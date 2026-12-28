import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class CameraOverride(unittest.TestCase):
    def test_preview_camera(self):
        shot=Shot("a",.25,camera="wide");idx=FrameTimeline(ShotTimeline([shot]))
        self.assertEqual(idx.summarize_render_jobs(0,6,camera_override="close")["camera_frames"],{"close":6})
        self.assertEqual(next(idx.iter_render_jobs(0,6))["camera"],"wide")
        self.assertEqual(shot.camera,"wide")
        with self.assertRaises(ValueError):list(idx.iter_render_jobs(0,6,camera_override="invalid"))

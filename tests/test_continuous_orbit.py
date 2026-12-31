import unittest
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
class ContinuousOrbit(unittest.TestCase):
    def test_split_and_clipped(self):
        idx=FrameTimeline(ShotTimeline([Shot("a",.5,"orbit"),Shot("b",.25,"wide")]))
        jobs=list(idx.iter_render_jobs(2,18,max_frames=4,continuous_orbit=True))
        self.assertEqual([(j["orbit_frame_offset"],j["orbit_total_frames"]) for j in jobs if j["camera"]=="orbit"],[(2,12),(6,12),(10,12)])
        self.assertTrue(all("orbit_frame_offset" not in j for j in jobs if j["camera"]=="wide"))
        self.assertTrue(all("orbit_frame_offset" not in j for j in idx.iter_render_jobs(0,18)))
    def test_override_and_invalid(self):
        idx=FrameTimeline(ShotTimeline([Shot("a",.25,"wide")]))
        self.assertEqual(next(idx.iter_render_jobs(0,6,camera_override="orbit",continuous_orbit=True))["orbit_total_frames"],6)
        with self.assertRaises(ValueError):list(idx.iter_render_jobs(0,6,continuous_orbit=1))

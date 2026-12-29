import unittest
from video_engine.blender_smoke import plan_orbit_camera
class OrbitCameraPlan(unittest.TestCase):
    def test_global_peak_and_split(self):
        for n in (4,7,8,17):
            for easing in ("linear","smooth"):
                whole=plan_orbit_camera(frames=n,orbit_degrees=-90,orbit_easing=easing)
                angles=whole["angles"]
                actual=max(abs(a-b) for a,b in zip(angles,angles[1:]))
                self.assertAlmostEqual(whole["peak_step_degrees"],actual)
                self.assertLessEqual(actual,whole["step_bound_degrees"]+1e-10)
                self.assertEqual(plan_orbit_camera(frames=2,orbit_total_frames=n,orbit_frame_offset=n-2,orbit_degrees=-90,orbit_easing=easing)["angles"],angles[-2:])
    def test_large_window_only_allocates_clip(self):
        r=plan_orbit_camera(frames=2,orbit_total_frames=100000,orbit_frame_offset=99998)
        self.assertEqual(len(r["angles"]),2);self.assertEqual(r["angles"][-1],-25)

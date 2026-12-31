import unittest
from video_engine.arm_ik3d import motion_speed_report
class Acceleration(unittest.TestCase):
    def test_vector_change(self):
        c=dict(schema_version=1,fps=24,poses=[{"hand":[x,0,0]} for x in (0,1,2,1,1)])
        r=motion_speed_report(c,max_acceleration=1000)["hands"]["primary"]
        self.assertEqual((r["peak_acceleration"],r["acceleration_samples"],r["over_acceleration_pairs"]),(1152,3,1))
        self.assertFalse(r["passed"])
        self.assertTrue(motion_speed_report(c,max_acceleration=1152)["passed"])
        self.assertNotIn("peak_acceleration",motion_speed_report(c)["hands"]["primary"])
        with self.assertRaises(ValueError):motion_speed_report(c,max_acceleration=-1)

    def test_jerk_vector_gate_and_packed_equivalence(self):
        from video_engine.arm_ik3d import pack_motion_contract
        c=dict(schema_version=1,fps=24,poses=[dict(shoulder=[0,0,0],elbow=[1,0,0],hand=[x,0,0],clamped=False) for x in (0,1,2,1,1)])
        opts=dict(max_jerk=30000,include_peak_frames=True,max_acceleration=1152)
        r=motion_speed_report(c,**opts)
        self.assertEqual(r,motion_speed_report(pack_motion_contract(c),**opts))
        h=r["hands"]["primary"]
        self.assertEqual((h["peak_jerk"],h["jerk_samples"],h["over_jerk_pairs"],h["peak_jerk_frame"]),(41472,2,1,4))
        self.assertFalse(r["passed"])
        self.assertTrue(motion_speed_report(c,max_jerk=41472)["passed"])
        self.assertNotIn("peak_jerk",motion_speed_report(c)["hands"]["primary"])
        for invalid in (-1,True,float("nan")):
            with self.assertRaisesRegex(ValueError,"jerk"):motion_speed_report(c,max_jerk=invalid)

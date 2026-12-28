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

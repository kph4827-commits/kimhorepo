import unittest
from video_engine.arm_ik3d import motion_speed_report,pack_motion_contract
class ClampedFraction(unittest.TestCase):
    def test_expanded_and_packed(self):
        c=dict(schema_version=1,fps=24,poses=[dict(shoulder=[0,0,0],elbow=[1,0,0],hand=[2,0,0],clamped=x) for x in (False,True,False,True)])
        r=motion_speed_report(c,max_clamped_fraction=.49)
        self.assertEqual(r,motion_speed_report(pack_motion_contract(c),max_clamped_fraction=.49))
        self.assertEqual((r["hands"]["primary"]["clamped_frames"],r["hands"]["primary"]["clamped_fraction"]),(2,.5))
        self.assertFalse(r["passed"]);self.assertTrue(motion_speed_report(c,max_clamped_fraction=.5)["passed"])
        del c["poses"][0]["clamped"]
        with self.assertRaises(ValueError):motion_speed_report(c,max_clamped_fraction=.5)

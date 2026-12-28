import unittest
from video_engine.arm_ik3d import motion_speed_report,pack_motion_contract
class ElbowSpeedGate(unittest.TestCase):
    def test_elbow_only_motion(self):
        c=dict(schema_version=1,fps=24,poses=[dict(shoulder=[0,0,0],elbow=[x,0,0],hand=[2,0,0],clamped=False) for x in (1,1,0)])
        r=motion_speed_report(c,max_elbow_speed=23)
        self.assertEqual(r,motion_speed_report(pack_motion_contract(c),max_elbow_speed=23))
        h=r["hands"]["primary"];self.assertEqual((h["peak_speed"],h["peak_elbow_speed"],h["over_elbow_speed_pairs"]),(0,24,1))
        self.assertFalse(r["passed"]);self.assertTrue(motion_speed_report(c,max_elbow_speed=24)["passed"])
        with self.assertRaises(ValueError):motion_speed_report(c,max_elbow_speed=True)

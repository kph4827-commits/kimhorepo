import unittest
from video_engine.arm_ik3d import motion_speed_report,pack_motion_contract
class ShoulderGate(unittest.TestCase):
    def test_shared_joint_diagnostics(self):
        c=dict(schema_version=1,fps=24,poses=[dict(shoulder=[x,0,0],elbow=[1,0,0],hand=[2,0,0],clamped=False) for x in (0,0,1)])
        r=motion_speed_report(c,max_shoulder_speed=23,max_elbow_speed=0)
        self.assertEqual(r,motion_speed_report(pack_motion_contract(c),max_shoulder_speed=23,max_elbow_speed=0))
        h=r["hands"]["primary"];self.assertEqual((h["peak_shoulder_speed"],h["over_shoulder_speed_pairs"],h["peak_elbow_speed"]),(24,1,0))
        self.assertFalse(r["passed"]);self.assertTrue(motion_speed_report(c,max_shoulder_speed=24)["passed"])

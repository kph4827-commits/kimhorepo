import unittest
from video_engine.arm_ik3d import motion_dual_hand_speed_peaks,pack_motion_contract
class DualSpeedCueTests(unittest.TestCase):
    def test_independent_packed_and_expanded_peaks(self):
        def poses(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        c=dict(schema_version=1,fps=24,poses=poses([0,1,2,2]),secondary_poses=poses([0,0,3,3]))
        for contract in (c,pack_motion_contract(c)):
            r=motion_dual_hand_speed_peaks(contract)
            self.assertEqual(r["primary_peaks"],[dict(frame=1,speed=24.)])
            self.assertEqual(r["secondary_peaks"],[dict(frame=2,speed=72.)])
        c["secondary_poses"].pop()
        with self.assertRaises(ValueError):motion_dual_hand_speed_peaks(c)

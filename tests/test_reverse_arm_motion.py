import unittest
from unittest.mock import patch
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,unpack_motion_contract,reverse_arm_motion
class ReverseMotion(unittest.TestCase):
    def test_reverse_equivalent_no_ik(self):
        a=arm_motion_contract((0,0,0),[(1,0,0),(0,1,0)],(0,0,1),steps_per_segment=3)
        packed=pack_motion_contract(a)
        with patch("video_engine.arm_ik3d._solve_validated",side_effect=AssertionError("IK")),patch("video_engine.arm_ik3d.unpack_motion_contract",side_effect=AssertionError("expand")):
            r=reverse_arm_motion(packed)
        self.assertEqual(unpack_motion_contract(r),reverse_arm_motion(a))
        self.assertEqual(reverse_arm_motion(r),packed)
        self.assertIsNot(r["pose_rows"][0],packed["pose_rows"][-1])
    def test_reject_metadata_and_bad_row(self):
        a={"schema_version":1,"fps":24,"format":"packed_pose_v1","pose_rows":[[0]*10]*2}
        with self.assertRaises(ValueError):reverse_arm_motion(a)
        with self.assertRaises(ValueError):reverse_arm_motion(dict(a,contact_events=[]))

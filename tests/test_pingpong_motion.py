import unittest
from unittest.mock import patch
from video_engine import arm_ik3d as m
class PingpongMotion(unittest.TestCase):
    def test_length_and_validation_reuse(self):
        a=m.arm_motion_contract((0,0,0),[(1,0,0),(0,1,0)],(0,0,1),steps_per_segment=4)
        for c,key in ((a,"poses"),(m.pack_motion_contract(a),"pose_rows")):
            with patch.object(m,"_validate_xyz",wraps=m._validate_xyz) as check,patch.object(m,"_solve_validated",side_effect=AssertionError("IK")):
                r=m.pingpong_arm_motion(c,max_frames=8)
                self.assertEqual(check.call_count,15)
            self.assertEqual(r[key],c[key]+list(reversed(c[key][1:-1])))
            self.assertIsNot(r[key][3],r[key][5])
            with self.assertRaisesRegex(ValueError,"budget"):m.pingpong_arm_motion(c,max_frames=7)
    def test_invalid_row(self):
        with self.assertRaises(ValueError):m.pingpong_arm_motion({"schema_version":1,"fps":24,"format":"packed_pose_v1","pose_rows":[[0]*10]*2})

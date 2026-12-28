import unittest
from unittest.mock import patch
from video_engine.arm_ik3d import arm_motion_contract,combine_bimanual_motion,pack_motion_contract,motion_speed_report
class PackedSpeed(unittest.TestCase):
    def test_direct_equal(self):
        a=arm_motion_contract((0,0,0),[(1,0,0),(0,1,0)],(0,0,1),steps_per_segment=4)
        c=combine_bimanual_motion(a,a);p=pack_motion_contract(c)
        with patch("video_engine.arm_ik3d.unpack_motion_contract",side_effect=AssertionError("unneeded unpack")):
            self.assertEqual(motion_speed_report(c,max_speed=20,max_idle_pairs=2),motion_speed_report(p,max_speed=20,max_idle_pairs=2))
        p["pose_rows"][0][0]=float("nan")
        with self.assertRaises(ValueError):motion_speed_report(p)

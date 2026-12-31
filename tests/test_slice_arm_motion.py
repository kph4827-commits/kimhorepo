import unittest
from unittest.mock import patch
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,unpack_motion_contract,slice_arm_motion
class SliceArmMotion(unittest.TestCase):
    def setUp(self):
        self.motion=arm_motion_contract((0,0,0),[(.5,0,0),(1.5,0,0)],(0,0,1),steps_per_segment=8)
    def test_packed_window_and_copy(self):
        packed=pack_motion_contract(self.motion)
        with patch("video_engine.arm_ik3d._solve_validated",side_effect=AssertionError("solved IK")),patch("video_engine.arm_ik3d.unpack_motion_contract",side_effect=AssertionError("expanded")):
            result=slice_arm_motion(packed,2,6,max_frames=4)
        self.assertEqual(result["pose_rows"],packed["pose_rows"][2:6])
        self.assertEqual(unpack_motion_contract(result),slice_arm_motion(self.motion,2,6,max_frames=4))
        result["pose_rows"][0][0]=99;self.assertNotEqual(result["pose_rows"][0],packed["pose_rows"][2])
    def test_validates_requested_window_only(self):
        packed=pack_motion_contract(self.motion);packed["pose_rows"][0]=["not selected"]
        self.assertEqual(len(slice_arm_motion(packed,2,5)["pose_rows"]),3)
        with self.assertRaises(ValueError):slice_arm_motion(packed,0,2)
        for a,b in ((True,4),(1,2),(-1,4),(1,100)):
            with self.assertRaisesRegex(ValueError,"slice bounds"):slice_arm_motion(packed,a,b)
        with self.assertRaisesRegex(ValueError,"slice bounds"):slice_arm_motion(packed,2,6,max_frames=3)

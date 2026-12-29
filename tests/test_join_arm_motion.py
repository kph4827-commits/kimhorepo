import unittest
from unittest.mock import patch
from video_engine.arm_ik3d import arm_motion_contract,join_arm_motion,pack_motion_contract,reverse_arm_motion,unpack_motion_contract
class JoinArmMotionTests(unittest.TestCase):
    def setUp(self):
        self.motion=arm_motion_contract((0,0,0),[(.5,0,0),(1.5,0,0)],(0,0,1),steps_per_segment=2,easing="sine")
    def test_join_packed_without_solving_or_expansion(self):
        a=pack_motion_contract(self.motion);b=reverse_arm_motion(a)
        with patch("video_engine.arm_ik3d._solve_validated",side_effect=AssertionError("IK solved")),patch("video_engine.arm_ik3d.unpack_motion_contract",side_effect=AssertionError("expanded packed poses")):
            result=join_arm_motion([a,b,a],max_frames=7)
        self.assertEqual(result["pose_rows"],a["pose_rows"]+b["pose_rows"][1:]+a["pose_rows"][1:])
        self.assertEqual(unpack_motion_contract(result),join_arm_motion([self.motion,reverse_arm_motion(self.motion),self.motion],max_frames=7))
        result["pose_rows"][0][0]=2
        self.assertEqual(a["pose_rows"][0][0],0)
    def test_fail_closed_for_discontinuity_and_mixed_formats(self):
        with self.assertRaisesRegex(ValueError,"Discontinuous"):
            join_arm_motion([self.motion,self.motion])
        self.assertEqual(len(join_arm_motion([self.motion,self.motion],require_continuity=False)["poses"]),6)
        with self.assertRaisesRegex(ValueError,"formats and FPS"):
            join_arm_motion([self.motion,pack_motion_contract(self.motion)])
        with self.assertRaisesRegex(ValueError,"frame budget"):
            join_arm_motion([self.motion,reverse_arm_motion(self.motion)],max_frames=4)
    def test_budget_rejects_before_copy(self):
        with patch("video_engine.arm_ik3d._transform_single_arm",side_effect=AssertionError("copied poses")):
            with self.assertRaisesRegex(ValueError,"frame budget"):
                join_arm_motion([self.motion]*10,max_frames=5)

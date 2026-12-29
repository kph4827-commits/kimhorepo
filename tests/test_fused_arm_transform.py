import unittest
from unittest.mock import patch
from video_engine import arm_ik3d as m
class FusedTransform(unittest.TestCase):
    def test_equivalent_half_validations(self):
        a=m.arm_motion_contract((0,0,0),[(1,0,0),(0,1,0)],(0,0,1),steps_per_segment=3)
        for c in (a,m.pack_motion_contract(a)):
            with patch.object(m,"_validate_xyz",wraps=m._validate_xyz) as check:
                separate=m.reverse_arm_motion(m.mirror_arm_motion(c,axis="y",origin=.25));n=check.call_count
                check.reset_mock();fused=m.mirror_arm_motion(c,axis="y",origin=.25,reverse=True)
                self.assertEqual(fused,separate);self.assertEqual(check.call_count*2,n)
    def test_invalid_flag(self):
        with self.assertRaisesRegex(ValueError,"reverse setting"):m.mirror_arm_motion({},reverse=1)

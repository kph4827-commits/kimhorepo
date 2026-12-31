import unittest
from math import dist
from unittest.mock import patch
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,translate_arm_motion,unpack_motion_contract
class TranslateArmTests(unittest.TestCase):
    def setUp(self):
        self.motion=arm_motion_contract((.5,0,1.5),[(1,0,.8),(.5,.7,1)],(0,0,1),upper=.6,lower=.6,steps_per_segment=2)
    def test_packed_and_expanded_translation_equivalent(self):
        packed=pack_motion_contract(self.motion);offset=(.125,-.25,.5)
        with patch("video_engine.arm_ik3d._solve_validated",side_effect=AssertionError("IK solved")),patch("video_engine.arm_ik3d.unpack_motion_contract",side_effect=AssertionError("expanded packed poses")):
            result=translate_arm_motion(packed,offset)
        moved=unpack_motion_contract(result)
        self.assertEqual(moved,translate_arm_motion(self.motion,offset))
        for before,after in zip(self.motion["poses"],moved["poses"]):
            for joint in ("shoulder","elbow","hand"):
                self.assertEqual(after[joint],[v+d for v,d in zip(before[joint],offset)])
            for j,k in (("shoulder","elbow"),("elbow","hand")):
                self.assertAlmostEqual(dist(before[j],before[k]),dist(after[j],after[k]))
        self.assertEqual(packed,pack_motion_contract(self.motion))
    def test_zero_independence_and_invalid_offset(self):
        packed=pack_motion_contract(self.motion);moved=translate_arm_motion(packed,(0,0,0))
        self.assertEqual(moved,packed);moved["pose_rows"][0][0]=0
        self.assertNotEqual(moved,packed)
        for offset in (None,[True,0,0],[float("nan"),0,0],[0,0]):
            with self.assertRaises(ValueError):translate_arm_motion(packed,offset)
        with self.assertRaisesRegex(ValueError,"Translated joint exceeds bounds"):translate_arm_motion(packed,(1e6,0,0))

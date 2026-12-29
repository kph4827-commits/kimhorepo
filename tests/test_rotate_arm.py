import unittest
from math import dist
from unittest.mock import patch
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,rotate_arm_motion,unpack_motion_contract
class RotateArmTests(unittest.TestCase):
    def setUp(self):
        self.motion=arm_motion_contract((0,0,0),[(.5,0,0),(1.5,0,0)],(0,0,1),steps_per_segment=2)
    def test_cardinal_and_packed_rotation(self):
        packed=pack_motion_contract(self.motion)
        with patch("video_engine.arm_ik3d._solve_validated",side_effect=AssertionError("solved IK")),patch("video_engine.arm_ik3d.unpack_motion_contract",side_effect=AssertionError("expanded packed poses")):
            actual=rotate_arm_motion(packed,degrees=90)
        self.assertEqual(unpack_motion_contract(actual),rotate_arm_motion(self.motion,degrees=90))
        for row,p in zip(actual["pose_rows"],packed["pose_rows"]):
            for base in (0,3,6):self.assertEqual(row[base:base+3],[-p[base+1],p[base],p[base+2]])
        self.assertEqual(rotate_arm_motion(actual,degrees=-90),packed)
    def test_pivot_and_bone_lengths_preserved(self):
        pivot=(.125,.25,.5);moved=rotate_arm_motion(self.motion,axis="y",degrees=31,origin=pivot)
        for a,b in zip(self.motion["poses"],moved["poses"]):
            for j in ("shoulder","elbow","hand"):self.assertAlmostEqual(dist(a[j],pivot),dist(b[j],pivot))
            for j,k in (("shoulder","elbow"),("elbow","hand")):self.assertAlmostEqual(dist(a[j],a[k]),dist(b[j],b[k]))
    def test_bounds_and_invalid(self):
        for options in ({"axis":"w"},{"degrees":True},{"degrees":361},{"origin":None}):
            with self.assertRaises(ValueError):rotate_arm_motion(self.motion,**options)
        with self.assertRaisesRegex(ValueError,"Rotated joint exceeds bounds"):rotate_arm_motion(self.motion,degrees=180,origin=(1e6,0,0))

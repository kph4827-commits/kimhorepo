import unittest,math
from unittest.mock import patch
from video_engine.arm_ik3d import arm_motion_contract,mirror_arm_motion
class MirrorArm(unittest.TestCase):
    def test_reflect_without_ik(self):
        c=arm_motion_contract((.5,0,0),[(1,0,0),(1,1,0)],(0,0,1),steps_per_segment=4)
        with patch("video_engine.arm_ik3d._solve_validated",side_effect=AssertionError("unneeded IK")):
            m=mirror_arm_motion(c)
        for p,q in zip(c["poses"],m["poses"]):
            self.assertAlmostEqual(p["hand"][0],-q["hand"][0]);self.assertAlmostEqual(math.dist(p["elbow"],p["hand"]),math.dist(q["elbow"],q["hand"]))
        self.assertEqual(mirror_arm_motion(m),c)
        m["poses"][0]["hand"][0]=100;self.assertNotEqual(c["poses"][0]["hand"][0],100)
        with self.assertRaises(ValueError):mirror_arm_motion(c,axis="bad")

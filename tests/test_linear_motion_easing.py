import unittest
from video_engine.arm_ik3d import timed_arm_motion_contract,moving_shoulder_contract
class LinearEasing(unittest.TestCase):
    def test_linear_vs_smooth_and_endpoint(self):
        keys=[(0,(.5,0,0)),(4,(1.5,0,0))]
        linear=timed_arm_motion_contract((0,0,0),keys,(0,1,0),easing="linear")
        smooth=timed_arm_motion_contract((0,0,0),keys,(0,1,0))
        self.assertAlmostEqual(linear["poses"][1]["hand"][0],.75)
        self.assertAlmostEqual(smooth["poses"][1]["hand"][0],.65625)
        self.assertEqual(linear["poses"][0],smooth["poses"][0])
        self.assertEqual(linear["poses"][-1],smooth["poses"][-1])
        with self.assertRaises(ValueError):timed_arm_motion_contract((0,0,0),keys,(0,1,0),easing="unknown")
    def test_moving_shoulder_uses_same_easing(self):
        m=moving_shoulder_contract([(0,(0,0,0),(.5,0,0)),(4,(1,0,0),(.5,0,0))],(0,1,0),easing="linear")
        self.assertAlmostEqual(m["poses"][1]["shoulder"][0],.25)
        self.assertAlmostEqual(m["poses"][1]["hand"][0],.75)

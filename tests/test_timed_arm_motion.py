import math,unittest
from video_engine.arm_ik3d import timed_arm_motion_contract
class TimedMotionTests(unittest.TestCase):
    def test_unequal_segments(self):
        keys=[(0,(1,0,0)),(3,(1,1,0)),(15,(0,1,0))]
        r=timed_arm_motion_contract((0,0,0),keys,(0,0,1))
        self.assertEqual(len(r["poses"]),16)
        for i,target in keys:self.assertLess(math.dist(r["poses"][i]["hand"],target),1e-8)
    def test_bad_order(self):
        with self.assertRaises(ValueError):timed_arm_motion_contract((0,0,0),[(0,(1,0,0)),(0,(0,1,0))],(0,0,1))

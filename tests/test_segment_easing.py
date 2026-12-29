import unittest
from unittest.mock import patch
from video_engine.arm_ik3d import moving_shoulder_contract,timed_arm_motion_contract,_eased_segment
class SegmentEasing(unittest.TestCase):
    def test_mixed_ease_and_budget(self):
        k=[(0,(0,0,0),(1,0,0)),(4,(1,0,0),(1,0,0)),(8,(2,0,0),(1,0,0))]
        r=moving_shoulder_contract(k,(0,0,1),segment_easings=["ease_in","ease_out"],max_frames=9)
        self.assertEqual([r["poses"][i]["shoulder"][0] for i in (2,4,6,8)],[.25,1,1.75,2])
        self.assertEqual(len(timed_arm_motion_contract((0,0,0),[(i,t) for i,_,t in k],(0,0,1),segment_easings=["ease_in","ease_out"])["poses"]),9)
        with patch("video_engine.arm_ik3d._solve_targets",side_effect=AssertionError("unneeded solve")):
            with self.assertRaises(ValueError):moving_shoulder_contract(k,(0,0,1),max_frames=8)
            with self.assertRaises(ValueError):moving_shoulder_contract(k,(0,0,1),segment_easings=["linear"])
    def test_stationary(self):
        with patch("video_engine.arm_ik3d._sub",side_effect=AssertionError("unneeded subtraction")):
            self.assertEqual(list(_eased_segment((1.,2.,3.),(1.,2.,3.),8,0,8)),[(1.,2.,3.)]*8)

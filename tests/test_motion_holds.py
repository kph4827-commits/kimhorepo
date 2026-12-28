import unittest
from unittest.mock import patch
from video_engine.arm_ik3d import timed_arm_motion_contract,insert_motion_holds
class MotionHoldsTests(unittest.TestCase):
    def test_no_recompute(self):
        a=timed_arm_motion_contract((0,0,0),[(0,(1,0,0)),(3,(0,1,0))],(0,0,1))
        a["contact_events"]=[{"frame":2,"event":"contact_candidate_end"}]
        with patch("video_engine.arm_ik3d._solve_validated",side_effect=AssertionError("unexpected IK")):
            b=insert_motion_holds(a,{1:3})
        self.assertEqual(len(b["poses"]),7);self.assertEqual(b["hold_ranges"],[[1,5]])
        self.assertEqual(b["poses"][1:5],[a["poses"][1]]*4)
        self.assertEqual(b["contact_events"][0]["frame"],5)
    def test_invalid_index(self):
        with self.assertRaises(ValueError):insert_motion_holds({"schema_version":1,"poses":[{},{}]},{2:1})

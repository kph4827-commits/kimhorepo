import unittest
from unittest.mock import patch
from video_engine.arm_ik3d import combine_bimanual_motion
from test_contact_hysteresis import contract
class ContactEventBudget(unittest.TestCase):
    def test_event_budget(self):
        a=contract([0]*5);b=contract([.1,.3,.1,.3,.1])
        self.assertEqual(len(combine_bimanual_motion(a,b,max_contact_events=6)["contact_events"]),6)
        with self.assertRaisesRegex(ValueError,"Contact event budget"):combine_bimanual_motion(a,b,max_contact_events=4)
        self.assertEqual(combine_bimanual_motion(a,b,min_contact_frames=2,max_contact_events=0)["contact_events"],[])
    def test_sync_fails_before_pose_scan(self):
        with patch("video_engine.arm_ik3d._validate_xyz",side_effect=AssertionError("unnecessary scan")):
            with self.assertRaisesRegex(ValueError,"Unsynchronized"):combine_bimanual_motion(contract([0]*5),contract([0]*4))

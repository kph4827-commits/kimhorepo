import unittest
from video_engine.arm_ik3d import timed_arm_motion_contract,combine_bimanual_motion
class BimanualTests(unittest.TestCase):
    def test_contact_window(self):
        a=timed_arm_motion_contract((-.5,0,0),[(0,(-1,0,0)),(3,(0,0,0))],(0,0,1))
        b=timed_arm_motion_contract((.5,0,0),[(0,(1,0,0)),(3,(0,0,0))],(0,0,1))
        c=combine_bimanual_motion(a,b,contact_distance=.1)
        self.assertEqual(c["contact_events"],[{"frame":3,"event":"contact_candidate_start"},{"frame":4,"event":"contact_candidate_end"}])
        self.assertEqual(len(c["secondary_poses"]),4)
        self.assertNotIn("secondary_poses",a)
    def test_mismatch(self):
        a=timed_arm_motion_contract((0,0,0),[(0,(1,0,0)),(2,(1,1,0))],(0,0,1))
        with self.assertRaises(ValueError):combine_bimanual_motion(a,{**a,"fps":30})

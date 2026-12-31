import unittest
from video_engine.arm_ik3d import combine_bimanual_motion
from test_contact_hysteresis import contract
class MinContactFrames(unittest.TestCase):
    def test_filter_short_contacts_and_keep_final_range(self):
        a=contract([0]*7);b=contract([.1,.3,.1,.1,.3,.1,.1])
        self.assertEqual([e["frame"] for e in combine_bimanual_motion(a,b)["contact_events"]],[0,1,2,4,5,7])
        c=combine_bimanual_motion(a,b,min_contact_frames=2)
        self.assertEqual([e["frame"] for e in c["contact_events"]],[2,4,5,7])
        self.assertEqual(combine_bimanual_motion(a,b,min_contact_frames=3)["contact_events"],[])
        with self.assertRaises(ValueError):combine_bimanual_motion(a,b,min_contact_frames=True)

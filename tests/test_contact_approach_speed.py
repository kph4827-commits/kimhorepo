import unittest
from video_engine.arm_ik3d import combine_bimanual_motion
from test_contact_hysteresis import contract
class ContactApproachSpeed(unittest.TestCase):
    def test_slow_entry_rejected_fast_entry_kept(self):
        a=contract([0]*7);b=contract([.16,.14,.14,.3,.09,.12,.3])
        self.assertEqual([e["frame"] for e in combine_bimanual_motion(a,b)["contact_events"]],[1,3,4,6])
        r=combine_bimanual_motion(a,b,min_approach_speed=2)
        self.assertEqual([e["frame"] for e in r["contact_events"]],[4,6])
        with self.assertRaises(ValueError):combine_bimanual_motion(a,b,min_approach_speed=float("nan"))
    def test_initial_contact_has_no_velocity_evidence(self):
        a=contract([0,0]);b=contract([.1,.1])
        self.assertEqual(combine_bimanual_motion(a,b,min_approach_speed=1)["contact_events"],[])

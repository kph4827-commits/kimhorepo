import unittest
from video_engine.arm_ik3d import timed_arm_motion_contract,insert_motion_holds
class SparseEvents(unittest.TestCase):
    def test_sparse_unsorted_boundaries(self):
        c=timed_arm_motion_contract((0,0,0),[(0,(1,0,0)),(9,(0,1,0))],(0,0,1))
        c["contact_events"]=[{"frame":i} for i in (10,0,7,7,1)]
        b=insert_motion_holds(c,{1:3,7:2,9:1})
        self.assertEqual([e["frame"] for e in b["contact_events"]],[16,0,10,10,1])
        self.assertEqual(len(b["poses"]),16)
        c["contact_events"].append({"frame":11})
        with self.assertRaises(ValueError):insert_motion_holds(c,{})

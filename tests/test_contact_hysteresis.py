import math,unittest
from unittest.mock import patch
from video_engine.arm_ik3d import combine_bimanual_motion
def contract(xs):
    return {"schema_version":1,"fps":24,"poses":[{"shoulder":[0,0,0],"elbow":[0,1,0],"hand":[x,0,0],"clamped":False} for x in xs]}
class ContactHysteresis(unittest.TestCase):
    def test_hysteresis_and_cached_distance(self):
        a=contract([0]*6);b=contract([.1,.16,.16,.16,.1,.3])
        old=combine_bimanual_motion(a,b)
        with patch.object(math,"dist",wraps=math.dist) as dist:
            new=combine_bimanual_motion(a,b,release_distance=.2)
        self.assertEqual([e["frame"] for e in old["contact_events"]],[0,1,4,5])
        self.assertEqual([e["frame"] for e in new["contact_events"]],[0,5])
        self.assertEqual(dist.call_count,4)
    def test_invalid_release(self):
        with self.assertRaises(ValueError):combine_bimanual_motion(contract([0,0]),contract([0,0]),release_distance=.1)

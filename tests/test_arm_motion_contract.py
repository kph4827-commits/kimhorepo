import json,unittest,math
from video_engine.arm_ik3d import arm_motion_contract
class MotionContractTests(unittest.TestCase):
    def test_json_and_fixed_length(self):
        c=arm_motion_contract((.61,0,1.65),[(.61,0,.9),(.61,-.6,1.65)],(1,0,0),steps_per_segment=7,upper=.4,lower=.4)
        self.assertEqual(c,json.loads(json.dumps(c)));self.assertEqual(len(c["poses"]),8)
        for p in c["poses"]:self.assertAlmostEqual(math.dist(p["elbow"],p["hand"]),.4)
    def test_invalid_fps(self):
        with self.assertRaises(ValueError):arm_motion_contract((0,0,0),[(1,0,0),(0,1,0)],(0,0,1),fps=0)

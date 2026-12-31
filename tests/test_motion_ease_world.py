import unittest
from unittest.mock import patch
from video_engine.arm_ik3d import moving_shoulder_contract,timed_arm_motion_contract,_vec,sample_arm_motion
class MotionEaseWorld(unittest.TestCase):
    def test_directional_easing_and_stream(self):
        keys=[(0,(0,0,0),(1,0,0)),(4,(1,0,0),(1,0,0))]
        with patch("video_engine.arm_ik3d._vec",wraps=_vec) as vec:
            a=moving_shoulder_contract(keys,(0,0,1),easing="ease_in")
            self.assertEqual(vec.call_count,5)
        b=moving_shoulder_contract(keys,(0,0,1),easing="ease_out")
        self.assertAlmostEqual(a["poses"][2]["shoulder"][0],.25);self.assertAlmostEqual(b["poses"][2]["shoulder"][0],.75)
        self.assertEqual(a["poses"][-1],b["poses"][-1]);self.assertEqual(a["poses"][-1]["hand"],[2,0,0])
        self.assertEqual(len(sample_arm_motion((0,0,0),[(1,0,0),(0,1,0)],(0,0,1),steps_per_segment=4,easing="ease_in")),5)
        self.assertEqual(len(timed_arm_motion_contract((0,0,0),[(0,(1,0,0)),(4,(0,1,0))],(0,0,1),easing="ease_out")["poses"]),5)

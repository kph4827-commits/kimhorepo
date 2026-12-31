import unittest
from unittest.mock import patch
from video_engine import arm_ik3d as m
class LoopCycles(unittest.TestCase):
    def test_repeat_without_revalidation(self):
        a=m.arm_motion_contract((0,0,0),[(1,0,0),(0,1,0)],(0,0,1),steps_per_segment=4)
        for c,key in ((a,"poses"),(m.pack_motion_contract(a),"pose_rows")):
            one=m.pingpong_arm_motion(c)
            with patch.object(m,"_validate_xyz",wraps=m._validate_xyz) as check:
                out=m.pingpong_arm_motion(c,cycles=3,max_frames=24)
                self.assertEqual(check.call_count,15)
            self.assertEqual(out[key],one[key]*3)
            self.assertIsNot(out[key][0],out[key][8])
            if key=="poses":self.assertIsNot(out[key][0]["hand"],out[key][8]["hand"])
    def test_invalid_budget(self):
        a=m.arm_motion_contract((0,0,0),[(1,0,0),(0,1,0)],(0,0,1),steps_per_segment=4)
        with self.assertRaises(ValueError):m.pingpong_arm_motion(a,cycles=3,max_frames=23)
        with self.assertRaises(ValueError):m.pingpong_arm_motion(a,cycles=True)

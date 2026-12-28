import unittest
from unittest.mock import patch
from video_engine import arm_ik3d as m
class StaticTargetReuse(unittest.TestCase):
    def test_held_target_only_solved_once(self):
        with patch.object(m,"_solve_validated",wraps=m._solve_validated) as solve:
            c=m.arm_motion_contract((0,0,0),[(1,0,0)]*3,(0,0,1),steps_per_segment=8)
        self.assertEqual((len(c["poses"]),solve.call_count),(17,1))
        self.assertEqual(c["poses"],[c["poses"][0]]*17)
        c["poses"][0]["hand"][0]=99
        self.assertEqual(c["poses"][1]["hand"][0],1)

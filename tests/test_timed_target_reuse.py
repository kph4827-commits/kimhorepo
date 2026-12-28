import unittest
from unittest.mock import patch
from video_engine import arm_ik3d as m
class TimedReuse(unittest.TestCase):
    def test_timed_and_moving_holds(self):
        with patch.object(m,"_solve_validated",wraps=m._solve_validated) as solve:
            c=m.timed_arm_motion_contract((0,0,0),[(0,(1,0,0)),(48,(1,0,0))],(0,0,1))
        self.assertEqual((len(c["poses"]),solve.call_count),(49,1))
        with patch.object(m,"_solve_validated",wraps=m._solve_validated) as solve:
            c=m.moving_shoulder_contract([(0,(0,0,0),(1,0,0)),(24,(1,0,0),(1,0,0))],(0,0,1))
        self.assertEqual(solve.call_count,1)
        self.assertEqual(c["poses"][-1]["hand"],[2,0,0])

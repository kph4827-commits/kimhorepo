import unittest
from unittest.mock import patch
from video_engine import arm_ik3d as m
class RecurringPoseCache(unittest.TestCase):
    def test_repeated_nonadjacent_targets(self):
        a=(1.,0.,0.);b=(0.,1.,0.)
        with patch.object(m,"_solve_validated",wraps=m._solve_validated) as solve:
            r=m.sample_arm_motion((0,0,0),[a,b,a,b,a],(0,0,1),steps_per_segment=1)
            self.assertEqual(solve.call_count,2)
        self.assertEqual(r[0],r[2]);self.assertEqual(r[1],r[3])
    def test_uniform_linear(self):
        c=m.arm_motion_contract((0,0,0),[(.5,0,0),(1.5,0,0)],(0,1,0),steps_per_segment=4,easing="linear")
        self.assertAlmostEqual(c["poses"][1]["hand"][0],.75)

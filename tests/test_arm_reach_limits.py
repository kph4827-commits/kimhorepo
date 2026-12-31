import math
import unittest
from unittest.mock import patch
from video_engine import arm_ik3d as m


class ReachLimitTests(unittest.TestCase):
    def test_nearly_equal_lengths_fold_exactly(self):
        # The inner radius is positive but smaller than the coincident
        # target epsilon. The elbow must still be collinear, not pole-facing.
        cases = [(1., .999999999999), (.999999999999, 1.),
                 (1e6, 999999.999999), (999999.999999, 1e6)]
        for upper, lower in cases:
            with self.subTest(upper=upper, lower=lower):
                pose = m.solve_arm_3d((0,0,0), (0,0,0), (0,0,1), upper, lower)
                self.assertEqual(pose.elbow, (upper if upper >= lower else -upper, 0., 0.))
                self.assertEqual(pose.hand, (abs(upper-lower), 0., 0.))
                self.assertTrue(pose.clamped)
                self.assertAlmostEqual(math.dist(pose.elbow,pose.hand),lower,places=7)

    def test_tiny_nonzero_target_preserves_direction(self):
        for y in (1e-13, 1e-320):
            p = m.solve_arm_3d((0,0,0),(0,y,0),(0,0,1),1.,.999999999999)
            self.assertEqual(p.elbow,(0.,1.,0.))
            self.assertEqual(p.hand,(0.,abs(1.-.999999999999),0.))
            self.assertTrue(p.clamped)

    def test_outer_reach_skips_pole_and_square_root(self):
        with patch.object(m,"_unit",side_effect=AssertionError("unneeded pole computation")), \
             patch.object(m,"sqrt",side_effect=AssertionError("unneeded square root")):
            for target in [(2.,0.,0.), (4.,0.,0.)]:
                pose = m.solve_arm_3d((0,0,0),target,(0,0,1))
                self.assertEqual(pose.elbow,(1.,0.,0.))
                self.assertEqual(pose.hand,(2.,0.,0.))
                self.assertEqual(pose.clamped,target[0]>2)

    def test_noncollinear_and_equal_length_fold_keep_pole(self):
        for target in [(1.,0.,0.), (0.,0.,0.)]:
            p = m.solve_arm_3d((0,0,0),target,(0,0,1))
            self.assertGreater(p.elbow[2],0)
            self.assertAlmostEqual(math.dist(p.shoulder,p.elbow),1.)
            self.assertAlmostEqual(math.dist(p.elbow,p.hand),1.)
            self.assertFalse(p.clamped)

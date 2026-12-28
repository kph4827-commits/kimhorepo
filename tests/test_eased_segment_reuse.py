import math
import unittest
from unittest.mock import patch
from video_engine import arm_ik3d as m


class EasedSegmentReuseTests(unittest.TestCase):
    def test_stationary_interpolation_is_constant_work(self):
        with patch.object(m, "_scale", wraps=m._scale) as scale:
            samples = list(m._eased_segment((1., 2., 3.), (1., 2., 3.), 9999, 0, 9999))
        self.assertEqual(scale.call_count, 1)
        self.assertEqual(samples, [(1., 2., 3.)] * 9999)

    def test_nonstationary_segments_match_legacy_formula(self):
        a, b = (.3, -.4, .8), (1.2, .6, -.2)
        for start, stop in ((0, 19), (1, 20)):
            expected = []
            for i in range(start, stop):
                t = i / 19
                u = t*t*(3-2*t)
                expected.append(tuple(x+(y-x)*u for x, y in zip(a, b)))
            self.assertEqual(list(m._eased_segment(a, b, 19, start, stop)), expected)

    def test_long_hold_and_motion_keep_world_coordinates_and_lengths(self):
        keys = [(0, (0,0,0), (1,0,0)), (2000, (0,0,0), (1,0,0)),
                (2005, (1,0,1), (0,1,0)), (3000, (1,0,1), (0,1,0))]
        result = m.moving_shoulder_contract(keys, (0,0,1), fps=30)
        self.assertEqual((len(result["poses"]), result["fps"]), (3001,30))
        for index, origin, target in keys:
            p = result["poses"][index]
            self.assertEqual(p["shoulder"], list(origin))
            self.assertLess(math.dist(p["hand"], tuple(a+b for a,b in zip(origin,target))), 1e-8)
        for p in result["poses"]:
            self.assertAlmostEqual(math.dist(p["shoulder"],p["elbow"]),1.)
            self.assertAlmostEqual(math.dist(p["elbow"],p["hand"]),1.)
        result["poses"][0]["hand"][0] = 99
        self.assertEqual(result["poses"][1]["hand"][0], 1)

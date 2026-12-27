import math
import unittest
from video_engine.arm_ik import solve_arm
from video_engine.anime_duel import duel_frame

class ArmIKTests(unittest.TestCase):
    def test_fixed_lengths_and_reach(self):
        for target in [(20,10),(80,0),(1,0),(0,0),(-10,-15)]:
            for bend in [-1,1]:
                arm=solve_arm((0,0),target,23,25,bend)
                self.assertAlmostEqual(math.dist(arm.shoulder,arm.elbow),23)
                self.assertAlmostEqual(math.dist(arm.elbow,arm.hand),25)
                if not arm.clamped:self.assertAlmostEqual(math.dist(arm.hand,target),0,places=6)
    def test_fighter_option(self):
        a=duel_frame(.35,160,90);b=duel_frame(.35,160,90,ik=True)
        self.assertEqual(a.size,b.size)
        self.assertNotEqual(a.tobytes(),b.tobytes())
        self.assertEqual(b.tobytes(),duel_frame(.35,160,90,ik=True).tobytes())
    def test_invalid(self):
        with self.assertRaises(ValueError):solve_arm((0,0),(5,6),upper=0)
        with self.assertRaises(ValueError):solve_arm((0,0),(float("nan"),0))

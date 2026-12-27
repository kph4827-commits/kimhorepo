import math
import unittest
from video_engine.leg_ik import solve_leg
from video_engine.footwork import footwork
from video_engine.anime_duel import duel_frame

class LegIKTests(unittest.TestCase):
    def test_fixed_segments_over_gait(self):
        for i in range(120):
            gait=footwork(i/100,stride=12)
            bx,by=gait["body"]
            for direction,key in [(-1,"left"),(1,"right")]:
                dx,dy=gait[key]
                leg=solve_leg((90+bx,112+by),(90+direction*23+dx,160+dy),bend=direction,ground_y=160)
                self.assertAlmostEqual(math.dist(leg.hip,leg.knee),28,places=6)
                self.assertAlmostEqual(math.dist(leg.knee,leg.ankle),28,places=6)
                self.assertLessEqual(leg.ankle[1],160+1e-6)
    def test_ground_and_reach(self):
        x=solve_leg((0,0),(10,80),ground_y=40)
        self.assertAlmostEqual(x.ankle[1],40)
        self.assertFalse(x.clamped)
        y=solve_leg((0,0),(100,80),ground_y=40)
        self.assertTrue(y.clamped)
        self.assertAlmostEqual(math.dist(y.hip,y.ankle),56)
    def test_duel_determinism(self):
        for t in (0,.65,1.1):
            a=duel_frame(t,160,90,ik=True)
            self.assertEqual(a.tobytes(),duel_frame(t,160,90,ik=True).tobytes())

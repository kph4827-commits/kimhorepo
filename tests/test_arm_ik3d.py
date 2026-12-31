import math,unittest
from video_engine.arm_ik3d import solve_arm_3d
class Arm3DTests(unittest.TestCase):
    def test_spatial_lengths_and_limits(self):
        for target in [(1,1,1),(40,1,1),(0,0,0),(.1,.1,0)]:
            q=solve_arm_3d((0,0,0),target,(0,0,1),2,1.5)
            self.assertAlmostEqual(math.dist(q.shoulder,q.elbow),2,places=7)
            self.assertAlmostEqual(math.dist(q.elbow,q.hand),1.5,places=7)
            if not q.clamped:self.assertAlmostEqual(math.dist(q.hand,target),0,places=7)
    def test_pole_and_degenerate(self):
        a=solve_arm_3d((0,0,0),(1,0,0),(0,0,1))
        b=solve_arm_3d((0,0,0),(1,0,0),(0,0,-1))
        self.assertGreater(a.elbow[2],0);self.assertLess(b.elbow[2],0)
        c=solve_arm_3d((0,0,0),(0,0,0),(0,0,0))
        self.assertAlmostEqual(math.dist(c.elbow,c.hand),1)
        self.assertEqual(c,solve_arm_3d((0,0,0),(0,0,0),(0,0,0)))
    def test_invalid(self):
        with self.assertRaises(ValueError):solve_arm_3d((0,0,0),(float("nan"),0,0),(0,0,1))

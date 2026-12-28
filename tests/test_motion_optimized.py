import unittest
from video_engine.arm_ik3d import sample_arm_motion,solve_arm_3d
class OptimizedMotionTests(unittest.TestCase):
    def test_matches_public_solver(self):
        a=(1.,0.,0.);b=(0.,1.,0.);s=(0,0,0);pole=(0,0,1)
        result=sample_arm_motion(s,[a,b],pole,steps_per_segment=16)
        for i,p in enumerate(result):
            t=i/16;u=t*t*(3-2*t)
            self.assertEqual(p,solve_arm_3d(s,(1-u,u,0),pole))
    def test_invalid_length(self):
        with self.assertRaises(ValueError):sample_arm_motion((0,0,0),[(1,0,0),(0,1,0)],(0,0,1),upper=0)

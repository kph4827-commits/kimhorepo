import unittest
from math import cos,pi
from video_engine.arm_ik3d import _eased_segment,arm_motion_contract,timed_arm_motion_contract,moving_shoulder_contract
class SineEasingTests(unittest.TestCase):
    def test_exact_boundaries_and_stationary_reuse(self):
        a=(1e6,1.,0.);b=(1e-6,0.,0.)
        for easing in ("smooth","linear","smoother","ease_in","ease_out","sine"):
            rows=list(_eased_segment(a,b,4,0,5,easing))
            self.assertIs(rows[0],a);self.assertIs(rows[-1],b)
        rows=list(_eased_segment(a,a,4,0,5,"sine"))
        self.assertTrue(all(v is rows[0] for v in rows))
    def test_sine_curve(self):
        a=(.5,0.,0.);b=(1.5,0.,0.)
        rows=list(_eased_segment(a,b,4,0,5,"sine"))
        for i,v in enumerate(rows):self.assertAlmostEqual(v[0],.5+(1-cos(pi*i/4))*.5)
        self.assertLess(rows[1][0],.75);self.assertGreater(rows[3][0],1.25)
    def test_timed_and_moving_sample_agree(self):
        a=(.5,0.,0.);b=(1.5,0.,0.);s=(0.,0.,0.);p=(0.,0.,1.)
        u=arm_motion_contract(s,[a,b],p,steps_per_segment=4,easing="sine")
        t=timed_arm_motion_contract(s,[(0,a),(4,b)],p,segment_easings=["sine"])
        m=moving_shoulder_contract([(0,s,a),(4,s,b)],p,easing="sine")
        self.assertEqual(u,t);self.assertEqual(t,m)

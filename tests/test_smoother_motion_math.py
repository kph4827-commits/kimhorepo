import unittest,random
from video_engine import arm_ik3d as m
class SmootherMotionMath(unittest.TestCase):
    def test_vector_arithmetic(self):
        rng=random.Random(52)
        for _ in range(100):
            a=tuple(rng.uniform(-2,2) for _ in range(3));b=tuple(rng.uniform(-2,2) for _ in range(3))
            self.assertEqual(m._dot(a,b),sum(x*y for x,y in zip(a,b)))
            self.assertEqual(m._add(a,b),tuple(x+y for x,y in zip(a,b)))
            self.assertEqual(m._sub(a,b),tuple(x-y for x,y in zip(a,b)))
            self.assertEqual(m._scale(a,.5),tuple(x*.5 for x in a))
    def test_smoother_easing(self):
        keys=[(0,(.5,0,0)),(4,(1.5,0,0))]
        r=m.timed_arm_motion_contract((0,0,0),keys,(0,1,0),easing="smoother")
        self.assertAlmostEqual(r["poses"][1]["hand"][0],.5+.103515625)
        self.assertEqual(r["poses"][0]["hand"],[.5,0,0])
        self.assertEqual(r["poses"][-1]["hand"],[1.5,0,0])

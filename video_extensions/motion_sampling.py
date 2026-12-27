"""Dependency-free scalar motion interpolation for video timelines."""
import math
from bisect import bisect_right

def sample(keys, t, easing="smooth"):
    """Sample sorted (seconds, value) pairs; clamp outside timeline."""
    if easing not in ("linear", "smooth", "smoother"):
        raise ValueError("unknown easing")
    keys = tuple(keys)
    if not keys or not math.isfinite(t):
        raise ValueError("finite time and keyframes required")
    if any(not math.isfinite(x) or not math.isfinite(y) for x,y in keys):
        raise ValueError("non-finite keyframe")
    times = [x for x,y in keys]
    if any(a >= b for a,b in zip(times,times[1:])):
        raise ValueError("keyframe times must strictly increase")
    i = bisect_right(times,t)
    if i == 0:
        return keys[0][1]
    if i == len(keys):
        return keys[-1][1]
    a,x = keys[i-1]
    b,y = keys[i]
    u = (t-a)/(b-a)
    if easing == "smooth":
        u = u*u*(3-2*u)
    elif easing == "smoother":
        u = u**3*(10+u*(-15+6*u))
    return (1-u)*x+u*y

def frames(keys, fps, count, easing="smooth"):
    """Stream frames at absolute timestamps to avoid accumulated drift."""
    if not math.isfinite(fps) or fps <= 0 or not isinstance(count,int) or count < 0:
        raise ValueError("invalid fps or frame count")
    keys = tuple(keys)
    for i in range(count):
        yield sample(keys, i/fps, easing)

if __name__ == "__main__":
    import unittest
    class MotionTests(unittest.TestCase):
        def test_endpoints(self):
            k = [(0,0),(1,10)]
            for mode in ("linear","smooth","smoother"):
                self.assertEqual(sample(k,-1,mode),0)
                self.assertEqual(sample(k,2,mode),10)
                self.assertEqual(sample(k,.5,mode),5)
        def test_frames(self):
            self.assertEqual(list(frames([(0,0),(1,4)],4,5,"linear")),[0,1,2,3,4])
        def test_invalid(self):
            with self.assertRaises(ValueError):
                sample([(0,0),(0,1)],0)
            with self.assertRaises(ValueError):
                list(frames([(0,0)],0,1))
    unittest.main()

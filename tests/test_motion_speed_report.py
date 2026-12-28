import unittest
from unittest.mock import patch
from math import dist
from video_engine.arm_ik3d import motion_speed_report
class MotionSpeed(unittest.TestCase):
    def test_stream_and_gate(self):
        c=dict(schema_version=1,fps=24,poses=[{"hand":[x,0,0]} for x in (0,0,1,1)])
        c["secondary_poses"]=[{"hand":[0,0,0]} for _ in range(4)]
        with patch("math.dist",wraps=dist) as p:
            r=motion_speed_report(c,max_speed=20)
            self.assertEqual(p.call_count,1)
        self.assertEqual(r["hands"]["primary"],dict(peak_speed=24,mean_speed=8,over_limit_pairs=1,passed=False))
        self.assertFalse(r["passed"]);self.assertTrue(r["hands"]["secondary"]["passed"])
        self.assertTrue(motion_speed_report(c,max_speed=24)["passed"])
        with self.assertRaises(ValueError):motion_speed_report(c,max_speed=-1)
        c["secondary_poses"].pop()
        with self.assertRaises(ValueError):motion_speed_report(c)

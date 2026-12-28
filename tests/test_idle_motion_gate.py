import unittest
from unittest.mock import patch
from math import dist
from video_engine.arm_ik3d import motion_speed_report
class IdleGate(unittest.TestCase):
    def test_consecutive_idle_pairs(self):
        c=dict(schema_version=1,fps=24,poses=[{"hand":[x,0,0]} for x in (0,0,0,1,1)])
        with patch("math.dist",wraps=dist) as p:
            r=motion_speed_report(c,max_idle_pairs=1)
            self.assertEqual(p.call_count,1)
        self.assertFalse(r["passed"]);self.assertEqual(r["hands"]["primary"]["longest_idle_pairs"],2)
        self.assertTrue(motion_speed_report(c,max_idle_pairs=2)["passed"])
        self.assertFalse(motion_speed_report(c,max_idle_pairs=2,max_speed=20)["passed"])
        self.assertNotIn("longest_idle_pairs",motion_speed_report(c)["hands"]["primary"])
        with self.assertRaises(ValueError):motion_speed_report(c,max_idle_pairs=True)

import unittest
from unittest.mock import patch
from math import dist
from video_engine.arm_ik3d import motion_speed_report
class MotionPathLength(unittest.TestCase):
    def test_path_length_and_no_extra_distance(self):
        c=dict(schema_version=1,fps=24,poses=[{"hand":[x,0,0]} for x in (0,1,1,0)])
        with patch("math.dist",wraps=dist) as p:
            r=motion_speed_report(c,max_path_length=1.9)
            self.assertEqual(p.call_count,2)
        self.assertEqual(r["hands"]["primary"]["path_length"],2)
        self.assertFalse(r["passed"]);self.assertTrue(motion_speed_report(c,max_path_length=2)["passed"])
        self.assertNotIn("path_length",motion_speed_report(c)["hands"]["primary"])
        with self.assertRaises(ValueError):motion_speed_report(c,max_path_length=True)

import unittest
from video_engine.arm_ik3d import motion_speed_report
class IdleFractionGate(unittest.TestCase):
    def test_fraction(self):
        c=dict(schema_version=1,fps=24,poses=[{"hand":[x,0,0]} for x in (0,0,1,1,2)])
        r=motion_speed_report(c,max_idle_fraction=.49,max_idle_pairs=1)
        h=r["hands"]["primary"];self.assertEqual((h["idle_pairs"],h["idle_fraction"],h["longest_idle_pairs"]),(2,.5,1))
        self.assertFalse(r["passed"]);self.assertTrue(motion_speed_report(c,max_idle_fraction=.5)["passed"])
        with self.assertRaises(ValueError):motion_speed_report(c,max_idle_fraction=True)

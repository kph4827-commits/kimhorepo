import unittest
from video_engine.arm_ik3d import segmented_motion_speed_report,motion_speed_report,pack_motion_contract
class SegmentedSpeedTests(unittest.TestCase):
    def test_cut_excluded_from_speed(self):
        c=dict(schema_version=1,fps=24,poses=[dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in (0,.1,.2,10,10.1,10.2)])
        for m in (c,pack_motion_contract(c)):
            self.assertFalse(motion_speed_report(m,max_speed=10)["passed"])
            result=segmented_motion_speed_report(m,[(0,3),(3,6)],max_speed=10,min_path_length=.1)
            self.assertTrue(result["passed"]);self.assertEqual(len(result["scenes"]),2)
            self.assertLess(result["scenes"][1]["motion"]["hands"]["primary"]["peak_speed"],3)

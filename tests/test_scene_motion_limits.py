import unittest
from video_engine.arm_ik3d import segmented_motion_speed_report,pack_motion_contract
class SceneLimits(unittest.TestCase):
    def test_scene_specific_gate_and_invalid_key(self):
        c=dict(schema_version=1,fps=24,poses=[dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in (0,.1,.2,10,10.5,11)])
        for m in (c,pack_motion_contract(c)):
            kw=dict(max_speed=4,scene_limits={3:{"max_speed":13}})
            self.assertTrue(segmented_motion_speed_report(m,[(0,3),(3,6)],**kw)["passed"])
            self.assertFalse(segmented_motion_speed_report(m,[(0,3),(3,6)],max_speed=4)["passed"])
            with self.assertRaisesRegex(ValueError,"Unknown scene"):segmented_motion_speed_report(m,[(0,3),(3,6)],scene_limits={2:{"max_speed":13}})

import unittest
from unittest.mock import patch
from video_engine.arm_ik3d import motion_speed_report,pack_motion_contract,_validate_xyz
class MinPathGate(unittest.TestCase):
    def test_minimum_and_packed_reuse(self):
        c=dict(schema_version=1,fps=24,poses=[dict(shoulder=[0,0,0],elbow=[1,0,0],hand=[1,x,0],clamped=False) for x in (0,1,0)])
        packed=pack_motion_contract(c)
        kw=dict(min_path_length=2,max_path_length=2,max_elbow_speed=0,max_shoulder_speed=0,max_bone_variation=1)
        with patch("video_engine.arm_ik3d._validate_xyz",wraps=_validate_xyz) as validate:
            actual=motion_speed_report(packed,**kw);self.assertEqual(validate.call_count,9)
            print("PACKED_VALIDATIONS before=15 after=%d"%validate.call_count)
        self.assertTrue(actual["passed"]);self.assertEqual(actual,motion_speed_report(c,**kw))
        self.assertFalse(motion_speed_report(c,min_path_length=2.1)["passed"])
        with self.assertRaises(ValueError):motion_speed_report(c,min_path_length=2,max_path_length=1)

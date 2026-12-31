import unittest
from unittest.mock import patch
from video_engine.arm_ik3d import pack_motion_contract,unpack_motion_contract
class MotionConversionBudget(unittest.TestCase):
    def test_budget_and_sync(self):
        p=dict(shoulder=[0,0,0],elbow=[1,0,0],hand=[1,1,0],clamped=False)
        c=dict(schema_version=1,fps=24,poses=[p]*4)
        compact=pack_motion_contract(c,max_frames=4)
        self.assertEqual(unpack_motion_contract(compact,max_frames=4),c)
        with patch("video_engine.arm_ik3d._validate_xyz",side_effect=AssertionError("unnecessary joint check")):
            with self.assertRaises(ValueError):pack_motion_contract(c,max_frames=3)
            with self.assertRaises(ValueError):unpack_motion_contract(compact,max_frames=3)
            with self.assertRaisesRegex(ValueError,"Unsynchronized"):pack_motion_contract(dict(c,secondary_poses=[p]*2))
            with self.assertRaisesRegex(ValueError,"Unsynchronized"):unpack_motion_contract(dict(compact,secondary_rows=compact["pose_rows"][:2]))

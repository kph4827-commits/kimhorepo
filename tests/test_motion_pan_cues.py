import unittest
from video_engine.arm_ik3d import plan_motion_effect_cues,pack_motion_contract
class MotionPanTests(unittest.TestCase):
    def test_packed_and_expanded(self):
        def poses(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        c=dict(schema_version=1,fps=24,poses=poses([0,1,1,1,1]),secondary_poses=poses([0,-2,-2,-2,-2]))
        for contract in (c,pack_motion_contract(c)):
            self.assertEqual([e["pan_milli"] for e in plan_motion_effect_cues(contract,pan_extent=2)["events"]],[500,-1000])
            self.assertNotIn("pan_milli",plan_motion_effect_cues(contract)["events"][0])
        with self.assertRaises(ValueError):plan_motion_effect_cues(c,pan_extent=0)

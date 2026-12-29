import unittest
from video_engine.arm_ik3d import plan_motion_effect_cues,pack_motion_contract
class MotionCueOffsetTests(unittest.TestCase):
    def test_offset_preserves_peak_pan_and_id(self):
        c=dict(schema_version=1,fps=24,poses=[dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in (0,2,1,1,1,1)])
        for contract in (c,pack_motion_contract(c)):
            a=plan_motion_effect_cues(contract,pan_extent=2)["events"][0]
            b=plan_motion_effect_cues(contract,pan_extent=2,timing_offset_frames=1)["events"][0]
            self.assertEqual((a["id"],a["pan_milli"],a["start_frame"]),(b["id"],b["pan_milli"],b["start_frame"]-1))
            self.assertEqual(plan_motion_effect_cues(contract,timing_offset_frames=-2)["events"],[])
        with self.assertRaises(ValueError):plan_motion_effect_cues(c,timing_offset_frames=True)

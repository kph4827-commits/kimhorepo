import unittest
from video_engine.arm_ik3d import plan_segmented_motion_effect_cues,pack_motion_contract
class SegmentedMotionTests(unittest.TestCase):
    def test_hard_cut_no_false_speed_peak(self):
        def poses(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        c=dict(schema_version=1,fps=24,poses=poses([0,0,0,0,10,10,11,11,11]))
        for contract in (c,pack_motion_contract(c)):
            r=plan_segmented_motion_effect_cues(contract,[(0,4),(4,9)],duration_frames=2,fade_in_frames=0,fade_out_frames=0)
            self.assertEqual([e["start_frame"] for e in r["events"]],[6])
            self.assertEqual(r["frames"],9)
            with self.assertRaises(ValueError):plan_segmented_motion_effect_cues(contract,[(0,4),(5,9)])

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


    def test_distinct_scene_sound_intents_and_validation(self):
        def rows(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        c=dict(schema_version=1,fps=24,poses=rows([0,0,1,1,1,10,10,11,11,11]))
        for contract in (c,pack_motion_contract(c)):
            kw=dict(duration_frames=2,fade_in_frames=0,fade_out_frames=0,
                    scene_cue_settings={0:{"source_id":"cloth","reference_speed":48},5:{"source_id":"step","timing_offset_frames":-1}})
            result=plan_segmented_motion_effect_cues(contract,[(0,5),(5,10)],**kw)
            self.assertEqual([(e["source_id"],e["start_frame"],e["gain_milli"]) for e in result["events"]],[("cloth",2,500),("step",6,1000)])
            self.assertEqual(len(plan_segmented_motion_effect_cues(contract,[(0,5),(5,10)],max_events=1,**kw)["events"]),1)
            with self.assertRaisesRegex(ValueError,"Unknown scene"):
                plan_segmented_motion_effect_cues(contract,[(0,5),(5,10)],scene_cue_settings={2:{"source_id":"bad"}})

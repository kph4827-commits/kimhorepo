import unittest
from video_engine.arm_ik3d import plan_motion_effect_cues,pack_motion_contract
class MotionEffectTests(unittest.TestCase):
    def test_gain_and_duration(self):
        def poses(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        c=dict(schema_version=1,fps=24,poses=poses([0,1,1,1,1]),secondary_poses=poses([0,2,2,2,2]))
        for contract in (c,pack_motion_contract(c)):
            r=plan_motion_effect_cues(contract,reference_speed=48)
            self.assertEqual([(e["id"],e["gain_milli"],e["end_frame_exclusive"]) for e in r["events"]],[("primary-1",500,4),("secondary-1",1000,4)])
            self.assertEqual(plan_motion_effect_cues(contract,reference_speed=48,duration_frames=5)["events"],[])
            self.assertEqual(len(plan_motion_effect_cues(contract,max_events=1)["events"]),1)
        with self.assertRaises(ValueError):plan_motion_effect_cues(c,reference_speed=0)


    def test_independent_character_cue_sources(self):
        from video_engine.arm_ik3d import plan_segmented_motion_effect_cues
        def poses(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        c=dict(schema_version=1,fps=24,poses=poses([0,1,1,1,1]),secondary_poses=poses([0,2,2,2,2]))
        for contract in (c,pack_motion_contract(c)):
            r=plan_segmented_motion_effect_cues(contract,[(0,5)],scene_cue_settings={0:{"source_by_hand":{"primary":"cloth","secondary":"armor"}}})
            self.assertEqual([e["source_id"] for e in r["events"]],["cloth","armor"])
            with self.assertRaisesRegex(ValueError,"hand cue source"):
                plan_motion_effect_cues(contract,source_by_hand={"third":"bad"})
        del c["secondary_poses"]
        with self.assertRaisesRegex(ValueError,"hand cue source"):
            plan_motion_effect_cues(c,source_by_hand={"secondary":"bad"})

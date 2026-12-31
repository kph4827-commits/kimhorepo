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

    def test_dual_timeline_peaks_without_cross_cut(self):
        def rows(xs):
            return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        c=dict(schema_version=1,fps=24,poses=rows([0,0,0,10,10,11]),secondary_poses=rows([0,1,1,20,21,21]))
        for m in (c,pack_motion_contract(c)):
            r=segmented_motion_speed_report(m,[(0,3),(3,6)],include_peak_frames=True,max_speed=24)
            self.assertTrue(r["passed"])
            self.assertEqual(r["scenes"][0]["timeline_peak_frames"]["primary"]["peak_speed_frame"],None)
            self.assertEqual(r["scenes"][1]["timeline_peak_frames"]["primary"]["peak_speed_frame"],5)
            self.assertEqual(r["scenes"][1]["timeline_peak_frames"]["secondary"]["peak_speed_frame"],4)
            self.assertEqual(r["scenes"][1]["motion"]["hands"]["primary"]["peak_speed_frame"],2)


    def test_independent_hand_limits_in_each_scene(self):
        def rows(xs):
            return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        c=dict(schema_version=1,fps=24,poses=rows([0,.1,.2,10,10.5,11]),secondary_poses=rows([0,.5,1,20,20.1,20.2]))
        for m in (c,pack_motion_contract(c)):
            r=segmented_motion_speed_report(m,[(0,3),(3,6)],max_speed=4,hand_max_speed={"secondary":13},
                    scene_limits={3:{"hand_max_speed":{"primary":13}}})
            self.assertTrue(r["passed"])
            self.assertEqual(r["scenes"][1]["motion"]["hand_max_speed"],{"primary":13,"secondary":4})
            self.assertFalse(segmented_motion_speed_report(m,[(0,3),(3,6)],max_speed=4)["passed"])
            with self.assertRaisesRegex(ValueError,"hand speed"):
                segmented_motion_speed_report(m,[(0,3),(3,6)],hand_max_speed={"third":9})

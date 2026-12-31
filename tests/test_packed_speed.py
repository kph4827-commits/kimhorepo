import unittest
from unittest.mock import patch
from video_engine.arm_ik3d import arm_motion_contract,combine_bimanual_motion,pack_motion_contract,motion_speed_report
class PackedSpeed(unittest.TestCase):
    def test_direct_equal(self):
        a=arm_motion_contract((0,0,0),[(1,0,0),(0,1,0)],(0,0,1),steps_per_segment=4)
        c=combine_bimanual_motion(a,a);p=pack_motion_contract(c)
        with patch("video_engine.arm_ik3d.unpack_motion_contract",side_effect=AssertionError("unneeded unpack")):
            self.assertEqual(motion_speed_report(c,max_speed=20,max_idle_pairs=2),motion_speed_report(p,max_speed=20,max_idle_pairs=2))
        p["pose_rows"][0][0]=float("nan")
        with self.assertRaises(ValueError):motion_speed_report(p)

    def test_only_requested_joint_slices(self):
        class Row(list):
            slices=0
            def __getitem__(self,k):
                if isinstance(k,slice):self.slices+=1
                return super().__getitem__(k)
        a=arm_motion_contract((0,0,0),[(1,0,0),(0,1,0)],(0,0,1),steps_per_segment=3)
        c=pack_motion_contract(a);c["pose_rows"]=[Row(p) for p in c["pose_rows"]]
        self.assertEqual(motion_speed_report(c),motion_speed_report(a))
        self.assertEqual(sum(p.slices for p in c["pose_rows"]),len(c["pose_rows"]))
        for p in c["pose_rows"]:p.slices=0
        kw=dict(max_bone_variation=.01,max_elbow_speed=25,max_shoulder_speed=25)
        self.assertEqual(motion_speed_report(c,**kw),motion_speed_report(a,**kw))
        self.assertEqual(sum(p.slices for p in c["pose_rows"]),3*len(c["pose_rows"]))
        c["pose_rows"][1][0]=float("nan")
        with self.assertRaises(ValueError):motion_speed_report(c)

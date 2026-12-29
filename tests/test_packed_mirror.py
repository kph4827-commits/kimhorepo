import unittest
from unittest.mock import patch
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,unpack_motion_contract,mirror_arm_motion
class PackedMirror(unittest.TestCase):
    def test_direct_matches_expanded(self):
        a=arm_motion_contract((0,0,0),[(1,0,0),(0,1,0)],(0,0,1),steps_per_segment=2)
        p=pack_motion_contract(a)
        with patch("video_engine.arm_ik3d.unpack_motion_contract",side_effect=AssertionError("expanded")):
            result=mirror_arm_motion(p,axis="y",origin=.25)
        self.assertEqual(unpack_motion_contract(result),mirror_arm_motion(a,axis="y",origin=.25))
        self.assertIsNot(result["pose_rows"][0],p["pose_rows"][0])
    def test_invalid_row(self):
        p={"schema_version":1,"fps":24,"format":"packed_pose_v1","pose_rows":[[0]*10]*2}
        with self.assertRaises(ValueError):mirror_arm_motion(p)

    def test_packed_transform_no_coordinate_slices(self):
        from video_engine.arm_ik3d import reverse_arm_motion,pingpong_arm_motion
        class NoSlice(list):
            def __getitem__(self,index):
                if isinstance(index,slice):raise AssertionError("unnecessary joint slice")
                return super().__getitem__(index)
        rows=[NoSlice([0,0,0,0,1,0,1,1,0,False]),NoSlice([0,0,0,0,1,0,0,1,1,False])]
        c=dict(schema_version=1,fps=24,format="packed_pose_v1",pose_rows=rows)
        self.assertEqual(mirror_arm_motion(c,axis="x")["pose_rows"][0][6],-1)
        self.assertEqual(reverse_arm_motion(c)["pose_rows"][0][8],1)
        self.assertEqual(len(pingpong_arm_motion(c,cycles=2)["pose_rows"]),4)
        self.assertEqual(rows[0][6],1)
        rows[0][0]=float("nan")
        with self.assertRaisesRegex(ValueError,"Invalid 3D vector"):mirror_arm_motion(c)

import unittest
from unittest.mock import patch
from video_engine import arm_ik3d as m
class SparsePackedWindows(unittest.TestCase):
    def test_materialize_only_union_validate_all(self):
        a=m.arm_motion_contract((0,0,0),[(1,0,0),(0,1,0)],(0,0,1),steps_per_segment=19)
        p=m.pack_motion_contract(m.combine_bimanual_motion(a,a))
        with patch.object(m,"_decode_packed_pose",wraps=m._decode_packed_pose) as decode:
            r=m.unpack_render_motion_windows(p,[(2,5),(4,7)])
            self.assertEqual(decode.call_count,40)
            self.assertEqual(sum(c.kwargs.get("materialize",True) for c in decode.call_args_list),10)
        self.assertEqual(r["poses"][2:7],a["poses"][2:7]);self.assertIsNone(r["poses"][0])
        self.assertIsNot(r["poses"][2]["hand"],r["secondary_poses"][2]["hand"])
        p["pose_rows"][19][0]=float("nan")
        with self.assertRaises(ValueError):m.unpack_render_motion_windows(p,[(2,5)])
    def test_bad_window(self):
        p={"schema_version":1,"fps":24,"format":"packed_pose_v1","pose_rows":[[0]*9+[False]]*2}
        with self.assertRaises(ValueError):m.unpack_render_motion_windows(p,[(0,3)])

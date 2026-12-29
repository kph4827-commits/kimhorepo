import unittest
from video_engine.arm_ik3d import unpack_render_motion_windows
class CountingRow(list):
    slices=0
    def __getitem__(self,key):
        if isinstance(key,slice):self.slices+=1
        return super().__getitem__(key)
class UnusedPoseSlices(unittest.TestCase):
    def test_sparse_validation(self):
        rows=[CountingRow([0]*9+[False]) for _ in range(20)]
        c=dict(schema_version=1,format="packed_pose_v1",fps=24,pose_rows=rows)
        r=unpack_render_motion_windows(c,[(3,7)])
        self.assertEqual(sum(row.slices for row in rows),12)
        self.assertEqual(sum(p is not None for p in r["poses"]),4)
        for invalid in (True,float("nan"),1e7):
            rows[0][0]=invalid
            with self.assertRaises(ValueError):unpack_render_motion_windows(c,[(3,7)])

    def test_selected_validation_and_independent_vectors(self):
        from unittest.mock import patch
        from video_engine import arm_ik3d as m
        rows=[[0,0,0,0,1,0,1,1,0,False] for _ in range(3)]
        c=dict(schema_version=1,format="packed_pose_v1",fps=24,pose_rows=rows)
        with patch.object(m,"_validate_xyz",side_effect=AssertionError("redundant vector validation")):
            out=m.unpack_render_motion_windows(c,[(0,2)])
        self.assertEqual(out["poses"][0]["elbow"],[0,1,0])
        out["poses"][0]["elbow"][1]=99
        self.assertEqual(out["poses"][1]["elbow"][1],1)
        self.assertEqual(rows[0][4],1)
        for invalid in (True,float("inf"),-1e7):
            rows[1][8]=invalid
            with self.assertRaisesRegex(ValueError,"Invalid 3D vector"):m.unpack_render_motion_windows(c,[(0,2)])

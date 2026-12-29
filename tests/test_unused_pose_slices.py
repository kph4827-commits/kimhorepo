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

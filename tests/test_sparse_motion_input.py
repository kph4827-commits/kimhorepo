import json,tempfile,unittest
from pathlib import Path
from video_engine.blender_smoke import _write_motion_input
class SparseMotionInput(unittest.TestCase):
    def test_omit_reused_pose_rows(self):
        a=dict(shoulder=[.6,0,1.65],elbow=[.7,0,1.15],hand=[1.,0,.9]);m=dict(poses=[a]*4,secondary_poses=[a]*4)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"poses.json"
            full=_write_motion_input(p,m);small=_write_motion_input(p,m,reuse_sources=[None,0,0,0])
            data=json.loads(p.read_text())
            self.assertEqual(data["poses"],[a,None,None,None]);self.assertEqual(data["secondary_poses"],[a,None,None,None])
            self.assertLess(small,full);self.assertEqual(m["poses"],[a]*4)
            with self.assertRaises(ValueError):_write_motion_input(p,m,reuse_sources=[None,1,0,0])
            print("MOTION_INPUT full=%d compact=%d"%(full,small))

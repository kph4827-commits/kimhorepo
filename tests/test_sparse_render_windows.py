import unittest
from unittest.mock import patch
from video_engine import arm_ik3d as m
from video_engine.render_job_cache import plan_scene_jobs
class SparseRenderWindows(unittest.TestCase):
    def test_keys_and_expansion_count(self):
        a=m.arm_motion_contract((0,0,0),[(1,0,0),(0,1,0)],(0,0,1),steps_per_segment=19)
        p=m.pack_motion_contract(a)
        jobs=[dict(start_frame=i,end_frame_exclusive=i+2,frames=2,fps=24) for i in (0,15)]
        expected=plan_scene_jobs("v",jobs,a)
        with patch.object(m,"_decode_packed_pose",wraps=m._decode_packed_pose) as decode:
            self.assertEqual(plan_scene_jobs("v",jobs,p),expected)
            self.assertEqual(decode.call_count,20)
            self.assertEqual(sum(c.kwargs.get("materialize",True) for c in decode.call_args_list),4)
        p["pose_rows"][19][9]=1
        with self.assertRaises(ValueError):plan_scene_jobs("v",jobs,p)

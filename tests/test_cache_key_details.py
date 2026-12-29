import unittest,tempfile,sys,types
from pathlib import Path
from unittest.mock import patch,Mock
from video_engine.render_job_cache import inspect_scene_jobs_cache
class CacheKeyDetails(unittest.TestCase):
    def test_repeat_key_and_preflight(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24)
        motion=dict(schema_version=1,fps=24,poses=[{"i":0},{"i":1}])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"cache";r=inspect_scene_jobs_cache(root,"1",[job,job],motion,include_keys=True)
            self.assertEqual(r["misses"],2);self.assertEqual(len(set(r["job_keys"])),1);self.assertEqual(r["unique_missing_keys"],r["job_keys"][:1])
            self.assertFalse(root.exists())
            dependency=types.ModuleType("video_engine.arm_ik3d");dependency.unpack_motion_contract=Mock(side_effect=AssertionError("unnecessary expansion"))
            with patch.dict(sys.modules,{"video_engine.arm_ik3d":dependency}):
                with self.assertRaisesRegex(ValueError,"Invalid render job batch"):inspect_scene_jobs_cache(root,"1",[job,job],{"format":"packed_pose_v1"},max_jobs=1)
            dependency.unpack_motion_contract.assert_not_called()

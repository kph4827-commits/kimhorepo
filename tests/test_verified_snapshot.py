import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from video_engine.render_job_cache import inspect_scene_jobs_cache,materialize_scene_job,verify_stage_artifact
class VerifiedSnapshot(unittest.TestCase):
    def test_repeat_and_budget(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);motion=dict(schema_version=1,fps=24,poses=[{"i":0},{"i":1}])
        def render(**kw):kw["output_path"].write_bytes(b"12345");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"cache";materialize_scene_job(root,"1",job,motion,renderer=render)
            with patch("video_engine.render_job_cache.verify_stage_artifact",wraps=verify_stage_artifact) as spy:
                baseline=inspect_scene_jobs_cache(root,"1",[job]*3,motion);self.assertEqual(spy.call_count,3)
                spy.reset_mock();r=inspect_scene_jobs_cache(root,"1",[job]*3,motion,reuse_verified_keys=True)
                self.assertEqual(spy.call_count,1);self.assertEqual(r["verified_unique_hits"],1);self.assertEqual(r["cached_bytes"],baseline["cached_bytes"])
                print("VERIFICATION_CALLS default=3 snapshot=1")
            with self.assertRaisesRegex(ValueError,"Total cached byte"):inspect_scene_jobs_cache(root,"1",[job]*3,motion,reuse_verified_keys=True,max_cached_bytes=14)

import unittest
from video_engine.render_job_cache import _prepare_scene_job
class RepeatCacheOption(unittest.TestCase):
    def test_opt_in_preserves_default_cache_identity(self):
        job={"start_frame":0,"end_frame_exclusive":2,"frames":2,"fps":24}
        motion={"schema_version":1,"fps":24,"poses":[{},{}]}
        default=_prepare_scene_job(job,motion)
        self.assertNotIn("reuse_repeated_frames",default)
        opted=_prepare_scene_job(job,motion,reuse_static_frames=True,reuse_repeated_frames=True)
        self.assertTrue(opted["reuse_repeated_frames"])
        with self.assertRaises(ValueError):_prepare_scene_job(job,motion,reuse_repeated_frames=True)

import tempfile,unittest
from pathlib import Path
from video_engine.stage_artifact import build_stage_cache_manifest,verify_stage_cache
class CacheKeyTests(unittest.TestCase):
    def test_input_and_version_changes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test";p.write_bytes(b"render")
            m=build_stage_cache_manifest(p,"render","1",{"fps":24,"frames":8})
            self.assertTrue(verify_stage_cache(p,m,"render","1",{"frames":8,"fps":24}))
            self.assertFalse(verify_stage_cache(p,m,"render","2",{"fps":24,"frames":8}))
            self.assertFalse(verify_stage_cache(p,m,"render","1",{"fps":30,"frames":8}))
            p.write_bytes(b"change")
            self.assertFalse(verify_stage_cache(p,m,"render","1",{"fps":24,"frames":8}))

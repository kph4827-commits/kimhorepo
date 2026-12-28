import tempfile,unittest
from pathlib import Path
from video_engine.stage_artifact import fingerprint_stage_artifact,verify_stage_artifact
class StageArtifactTests(unittest.TestCase):
    def test_resume_validation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"frame.bin";p.write_bytes(b"frame-01")
            m=fingerprint_stage_artifact(p)
            self.assertTrue(verify_stage_artifact(p,m))
            p.write_bytes(b"frame-02")
            self.assertFalse(verify_stage_artifact(p,m))
            p.unlink();self.assertFalse(verify_stage_artifact(p,m))
    def test_limits(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"frame";p.write_bytes(b"abc")
            with self.assertRaises(ValueError):fingerprint_stage_artifact(p,max_bytes=2)
            p.write_bytes(b"")
            with self.assertRaises(ValueError):fingerprint_stage_artifact(p)

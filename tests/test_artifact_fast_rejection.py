import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from video_engine import stage_artifact as s
class ArtifactFastRejection(unittest.TestCase):
    def test_hash_only_when_size_and_digest_valid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"clip";p.write_bytes(b"abc")
            m=s.fingerprint_stage_artifact(p)
            with patch.object(s,"fingerprint_stage_artifact",wraps=s.fingerprint_stage_artifact) as digest:
                self.assertFalse(s.verify_stage_artifact(p,dict(m,bytes=4)))
                self.assertFalse(s.verify_stage_artifact(p,dict(m,sha256="invalid")))
                self.assertEqual(digest.call_count,0)
                self.assertTrue(s.verify_stage_artifact(p,m))
                p.write_bytes(b"abd")
                self.assertFalse(s.verify_stage_artifact(p,m))
                self.assertEqual(digest.call_count,2)

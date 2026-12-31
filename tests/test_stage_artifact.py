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
    def test_snapshot_copies_and_hashes_once_preserving_source(self):
        from unittest.mock import patch
        from video_engine import stage_artifact as a
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"source";dest=Path(d)/"verified"
            source.write_bytes(b"sample clip")
            fp=a.fingerprint_stage_artifact(source)
            with patch.object(a,"_read_stage_artifact",wraps=a._read_stage_artifact) as read:
                self.assertEqual(a.snapshot_verified_stage_artifact(source,fp,dest),fp)
                self.assertEqual(read.call_count,1)
            self.assertEqual(source.read_bytes(),dest.read_bytes())
            with self.assertRaises(FileExistsError):a.snapshot_verified_stage_artifact(source,fp,dest)
            source.write_bytes(b"wrong bytes")
            with self.assertRaisesRegex(ValueError,"match manifest"):
                a.snapshot_verified_stage_artifact(source,fp,Path(d)/"bad")
            self.assertFalse((Path(d)/"bad").exists())
            self.assertEqual(dest.read_bytes(),b"sample clip")
            alias=Path(d)/"alias";alias.symlink_to(source)
            with self.assertRaises(ValueError):a.snapshot_verified_stage_artifact(alias,fp,Path(d)/"bad2")

    def test_snapshot_resume_reuses_exact_destination_without_source_read(self):
        from unittest.mock import patch
        from video_engine import stage_artifact as a
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"source";dest=Path(d)/"snapshot"
            source.write_bytes(b"original");fp=a.fingerprint_stage_artifact(source)
            a.snapshot_verified_stage_artifact(source,fp,dest)
            source.unlink()
            with patch.object(a,"_read_stage_artifact",wraps=a._read_stage_artifact) as read:
                self.assertEqual(a.snapshot_verified_stage_artifact(source,fp,dest,reuse_existing=True),fp)
                self.assertEqual(read.call_count,1)
                self.assertEqual(read.call_args.args[0],dest)
            dest.write_bytes(b"tampered")
            with self.assertRaises(FileExistsError):a.snapshot_verified_stage_artifact(source,fp,dest,reuse_existing=True)
            self.assertEqual(dest.read_bytes(),b"tampered")

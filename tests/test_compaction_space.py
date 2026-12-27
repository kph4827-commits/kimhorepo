import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from video_engine.checkpoint_storage import compaction_space,compact_checkpoint,InsufficientDiskSpace
from video_engine.frame_checkpoint import FrameCheckpoint
from video_engine.work_lease import LeaseStore

class SpaceTests(unittest.TestCase):
    def test_estimate_and_both_volumes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"db";FrameCheckpoint(p,"job",1,2)
            with patch("video_engine.checkpoint_storage.shutil.disk_usage",side_effect=[SimpleNamespace(free=10**9),SimpleNamespace(free=0)]):
                r=compaction_space(p,reserve_bytes=10)
            self.assertGreaterEqual(r.required_bytes,2*p.stat().st_size+10)
            self.assertFalse(r.sufficient)
    def test_compaction_rejects_without_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"db";c=FrameCheckpoint(p,"job",1,2);c.put(0,b"aa")
            with patch("video_engine.checkpoint_storage.shutil.disk_usage",return_value=SimpleNamespace(free=0)):
                with self.assertRaises(InsufficientDiskSpace):compact_checkpoint(p,expected_job_key="job")
            self.assertEqual(c.get(0),b"aa")
            store=LeaseStore(p);lease=store.acquire("job","next");store.release(lease)

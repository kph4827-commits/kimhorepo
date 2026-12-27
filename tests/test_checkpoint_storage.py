import tempfile
import unittest
from pathlib import Path
from video_engine.frame_checkpoint import FrameCheckpoint
from video_engine.checkpoint_storage import cache_stats,clear_checkpoint_frames
from video_engine.work_lease import LeaseStore,LeaseBusy

class CacheStorageTests(unittest.TestCase):
    def test_measure_and_clear(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.db";c=FrameCheckpoint(p,"job",3,256)
            c.put(0,b"a"*256);c.put(2,b"b"*256)
            s=cache_stats(p);self.assertEqual((s.saved_frames,s.raw_payload_bytes),(2,512))
            self.assertEqual(clear_checkpoint_frames(p,expected_job_key="job"),2)
            s=cache_stats(p);self.assertEqual(s.saved_frames,0);self.assertEqual(s.raw_payload_bytes,0)
            self.assertTrue(p.exists());self.assertIsNone(c.get(0))
            c.put(1,b"z"*256);self.assertEqual(c.get(1),b"z"*256)
    def test_active_lease_blocks(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.db";c=FrameCheckpoint(p,"job",1,2)
            store=LeaseStore(p);token=store.acquire("job","render")
            c.put(0,b"aa",lease=token)
            with self.assertRaises(LeaseBusy):clear_checkpoint_frames(p,expected_job_key="job")
            self.assertEqual(c.get(0),b"aa")
            store.release(token)
    def test_identity_check(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.db";c=FrameCheckpoint(p,"job",1,2);c.put(0,b"aa")
            with self.assertRaises(ValueError):clear_checkpoint_frames(p,expected_job_key="wrong")
            self.assertEqual(cache_stats(p).saved_frames,1)

import tempfile,unittest
from pathlib import Path
from video_engine.frame_checkpoint import FrameCheckpoint
from video_engine.checkpoint_storage import compact_checkpoint,clear_checkpoint_frames
from video_engine.work_lease import LeaseStore,LeaseBusy

class CompactTests(unittest.TestCase):
    def test_reclaim_after_clear(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.db";c=FrameCheckpoint(p,"job",5,128*1024)
            for i in range(5):c.put(i,bytes([i])*c.size)
            clear_checkpoint_frames(p,expected_job_key="job")
            c.put(2,b"z"*c.size)
            before,after=compact_checkpoint(p,expected_job_key="job")
            self.assertLess(after.db_bytes,before.db_bytes)
            self.assertEqual(after.saved_frames,1)
            self.assertEqual(c.get(2),b"z"*c.size)
    def test_active_and_wrong_job(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.db";c=FrameCheckpoint(p,"job",1,2)
            store=LeaseStore(p);token=store.acquire("job","render")
            with self.assertRaises(LeaseBusy):compact_checkpoint(p,expected_job_key="job")
            with self.assertRaises(ValueError):compact_checkpoint(p,expected_job_key="wrong")
            store.release(token)
    def test_wal_rejected_without_deleting_frames(self):
        import sqlite3
        from contextlib import closing
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.db";c=FrameCheckpoint(p,"job",1,2);c.put(0,b"aa")
            with closing(sqlite3.connect(p)) as db:
                self.assertEqual(db.execute("PRAGMA journal_mode=WAL").fetchone()[0],"wal")
            with self.assertRaises(ValueError):compact_checkpoint(p,expected_job_key="job")
            self.assertEqual(c.get(0),b"aa")
            store=LeaseStore(p);token=store.acquire("job","next");store.release(token)

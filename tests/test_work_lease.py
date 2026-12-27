import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from video_engine.work_lease import LeaseStore,LeaseBusy,LeaseLost
from video_engine.frame_checkpoint import FrameCheckpoint

class LeaseTests(unittest.TestCase):
    def test_concurrent_acquisition(self):
        with tempfile.TemporaryDirectory() as d:
            store=LeaseStore(Path(d)/"a.db")
            def claim(i):
                try:return store.acquire("render",str(i))
                except LeaseBusy:return None
            with ThreadPoolExecutor(max_workers=8) as p:
                winners=[v for v in p.map(claim,range(12)) if v]
            self.assertEqual(len(winners),1)
            store.release(winners[0])
            self.assertEqual(store.acquire("render","new").generation,2)
    def test_expire_renew_fence(self):
        with tempfile.TemporaryDirectory() as d:
            now=[100.]
            s=LeaseStore(Path(d)/"a.db",clock=lambda:now[0])
            a=s.acquire("render","first",5)
            now[0]=103;s.renew(a,5)
            now[0]=107
            with self.assertRaises(LeaseBusy):s.acquire("render","second",5)
            now[0]=109;b=s.acquire("render","second",5)
            self.assertEqual(b.generation,a.generation+1)
            with self.assertRaises(LeaseLost):s.fenced_write(a,lambda db:None)
            self.assertEqual(s.fenced_write(b,lambda db:db.execute("SELECT 42").fetchone()[0]),42)
    def test_checkpoint_fence(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"cache.db"
            c=FrameCheckpoint(path,"job",2,2)
            s=LeaseStore(path)
            a=s.acquire("job","first");c.put(0,b"aa",lease=a)
            s.release(a)
            b=s.acquire("job","second")
            with self.assertRaises(LeaseLost):c.put(1,b"bb",lease=a)
            c.put(1,b"bb",lease=b)
            self.assertEqual(c.get(1),b"bb")

import sqlite3
import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from video_engine.frame_checkpoint import FrameCheckpoint

class CheckpointTests(unittest.TestCase):
    def test_resume(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"cache.db"
            c=FrameCheckpoint(path,"job1",4,2)
            def partial(i):
                if i==2: raise RuntimeError("interrupted")
                return bytes([i])*2
            with self.assertRaises(RuntimeError): list(c.frames(partial))
            called=[]
            c=FrameCheckpoint(path,"job1",4,2)
            frames=list(c.frames(lambda i: called.append(i) or bytes([i])*2))
            self.assertEqual(called,[2,3])
            self.assertEqual(frames,[bytes([i])*2 for i in range(4)])
            with self.assertRaises(ValueError): FrameCheckpoint(path,"job2",4,2)
    def test_concurrent_same_frame_and_conflict(self):
        with tempfile.TemporaryDirectory() as d:
            c=FrameCheckpoint(Path(d)/"cache.db","a",1,2)
            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(lambda _:c.put(0,b"aa"),range(8)))
            self.assertEqual(c.get(0),b"aa")
            with self.assertRaises(ValueError): c.put(0,b"bb")
    def test_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"cache.db"
            c=FrameCheckpoint(path,"a",1,2)
            c.put(0,b"aa")
            with sqlite3.connect(path) as db: db.execute("UPDATE frame SET data=?",(b"bb",))
            with self.assertRaisesRegex(ValueError,"Corrupt"):c.get(0)

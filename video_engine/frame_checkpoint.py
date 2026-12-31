"""Durable local raw-frame checkpoint with identity and digest verification.

Use a new job_key whenever inputs or renderer version change. SQLite provides
transactional writes on a local filesystem; this is not a PC/mobile network lock.
"""
from contextlib import closing
import hashlib
import sqlite3
from .work_lease import verify_lease


class FrameCheckpoint:
    def __init__(self, path, job_key, frame_count, frame_bytes):
        if not isinstance(job_key,str) or not job_key.strip():
            raise ValueError("job_key must identify inputs and renderer")
        if type(frame_count) is not int or frame_count < 1 or type(frame_bytes) is not int or frame_bytes < 1:
            raise ValueError("Invalid frame count or byte length")
        self.path=str(path)
        self.count=frame_count
        self.size=frame_bytes
        self.identity=(job_key,frame_count,frame_bytes)
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS job (id INTEGER PRIMARY KEY CHECK(id=1), key TEXT, count INTEGER, size INTEGER)")
            db.execute("CREATE TABLE IF NOT EXISTS frame (idx INTEGER PRIMARY KEY, data BLOB NOT NULL, sha TEXT NOT NULL)")
            db.execute("INSERT OR IGNORE INTO job VALUES(1,?,?,?)",self.identity)
            row=db.execute("SELECT key,count,size FROM job WHERE id=1").fetchone()
            if row!=self.identity:
                raise ValueError("Checkpoint identity mismatch")

    def _connect(self):
        return sqlite3.connect(self.path,timeout=15)

    def _index(self,index):
        if type(index) is not int or not 0<=index<self.count:
            raise IndexError("Frame index out of range")

    def _digest(self,data):
        return hashlib.sha256(data).hexdigest()

    def get(self,index):
        self._index(index)
        with closing(self._connect()) as db:
            row=db.execute("SELECT data,sha FROM frame WHERE idx=?",(index,)).fetchone()
        if row is None:
            return None
        data,digest=row
        if len(data)!=self.size or self._digest(data)!=digest:
            raise ValueError(f"Corrupt checkpoint frame {index}")
        return data

    def put(self,index,data,*,lease=None):
        self._index(index)
        if not isinstance(data,bytes) or len(data)!=self.size:
            raise ValueError("Invalid raw frame")
        digest=self._digest(data)
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if lease is not None:
                if lease.scope!=self.identity[0]:
                    raise ValueError("Lease scope must match checkpoint job key")
                verify_lease(db,lease)
            row=db.execute("SELECT sha,data FROM frame WHERE idx=?",(index,)).fetchone()
            if row is None:
                db.execute("INSERT INTO frame VALUES(?,?,?)",(index,data,digest))
            elif row!=(digest,data):
                raise ValueError(f"Conflicting checkpoint frame {index}")

    def frames(self,renderer):
        """Yield ordered frames; a renderer error leaves prior frames reusable."""
        for i in range(self.count):
            frame=self.get(i)
            if frame is None:
                frame=renderer(i)
                self.put(i,frame)
            yield frame

"""Explicit local checkpoint accounting and lease-protected logical cleanup."""
from dataclasses import dataclass
from contextlib import closing
from pathlib import Path
from uuid import uuid4
import sqlite3
import shutil
import tempfile
from .work_lease import LeaseStore,LeaseLost,verify_lease

@dataclass(frozen=True)
class CacheStats:
    job_key: str
    saved_frames: int
    raw_payload_bytes: int
    db_bytes: int
    sidecar_bytes: int
    free_page_bytes: int

def cache_stats(path):
    path=Path(path).resolve(strict=True)
    with closing(sqlite3.connect(path,timeout=15)) as db:
        db.execute("BEGIN")
        row=db.execute("SELECT key FROM job WHERE id=1").fetchone()
        if row is None:raise ValueError("Missing checkpoint identity")
        count,payload=db.execute("SELECT COUNT(*),COALESCE(SUM(length(data)),0) FROM frame").fetchone()
        page_size=db.execute("PRAGMA page_size").fetchone()[0]
        free=db.execute("PRAGMA freelist_count").fetchone()[0]
    sidecar=0
    for suffix in ("-wal","-shm","-journal"):
        try:sidecar+=Path(str(path)+suffix).stat().st_size
        except FileNotFoundError:pass
    return CacheStats(row[0],count,payload,path.stat().st_size,sidecar,free*page_size)

def clear_checkpoint_frames(path,*,expected_job_key):
    """Explicitly clear frame payload, preserving DB and job identity.

    An active cooperative lease blocks cleanup. SQLite pages may remain
    allocated for reuse; no file deletion, VACUUM or directory cleanup occurs.
    All concurrent writers must use the same database and cooperative leases.
    """
    stats=cache_stats(path)
    if stats.job_key!=expected_job_key:raise ValueError("Checkpoint identity mismatch")
    store=LeaseStore(path)
    token=store.acquire(expected_job_key,"cleanup-"+uuid4().hex,ttl=60.)
    try:
        def purge(db):
            row=db.execute("SELECT key FROM job WHERE id=1").fetchone()
            if row!=(expected_job_key,):raise ValueError("Checkpoint identity mismatch")
            return db.execute("DELETE FROM frame").rowcount
        return store.fenced_write(token,purge)
    finally:
        try:store.release(token)
        except LeaseLost:pass


@dataclass(frozen=True)
class CompactionSpace:
    required_bytes: int
    free_db_bytes: int
    free_temp_bytes: int

    @property
    def sufficient(self):
        return min(self.free_db_bytes,self.free_temp_bytes)>=self.required_bytes

class InsufficientDiskSpace(RuntimeError):pass

def compaction_space(path,*,reserve_bytes=32*1024**2):
    """Conservative local preflight estimate: 2x DB plus sidecars and reserve.

    Checks DB and default temporary directories. Actual SQLite temp placement,
    filesystem quotas and concurrent disk consumption may differ.
    """
    if type(reserve_bytes) is not int or reserve_bytes<0:
        raise ValueError("Invalid disk reserve")
    path=Path(path).resolve(strict=True)
    stats=cache_stats(path)
    required=2*stats.db_bytes+stats.sidecar_bytes+reserve_bytes
    return CompactionSpace(required,shutil.disk_usage(path.parent).free,
                           shutil.disk_usage(tempfile.gettempdir()).free)

def compact_checkpoint(path,*,expected_job_key,reserve_bytes=32*1024**2):
    """Explicit in-place VACUUM of a local rollback-journal checkpoint.

    Preserve all frames and identity, acquire the cooperative job lease and
    hold SQLite's exclusive locking mode across the VACUUM. WAL is rejected.
    Requires temporary free disk space; not a distributed storage operation.
    Returns before/after stats, never deletes cache frames.
    """
    path=Path(path).resolve(strict=True)
    before=cache_stats(path)
    if before.job_key!=expected_job_key:raise ValueError("Checkpoint identity mismatch")
    store=LeaseStore(path)
    token=store.acquire(expected_job_key,"compact-"+uuid4().hex,ttl=3600.)
    try:
        before=cache_stats(path)
        space=compaction_space(path,reserve_bytes=reserve_bytes)
        if not space.sufficient:
            raise InsufficientDiskSpace(f"Need {space.required_bytes} free bytes for compaction")
        with closing(sqlite3.connect(path,timeout=15,isolation_level=None)) as db:
            if db.execute("PRAGMA journal_mode").fetchone()[0].lower()!="delete":
                raise ValueError("Compaction requires DELETE journal mode")
            db.execute("PRAGMA locking_mode=EXCLUSIVE")
            db.execute("BEGIN EXCLUSIVE")
            try:
                verify_lease(db,token)
                if db.execute("SELECT key FROM job WHERE id=1").fetchone()!=(expected_job_key,):
                    raise ValueError("Checkpoint identity mismatch")
                db.execute("COMMIT")
            except BaseException:
                db.execute("ROLLBACK")
                raise
            db.execute("VACUUM")
        return before,cache_stats(path)
    finally:
        try:store.release(token)
        except LeaseLost:pass

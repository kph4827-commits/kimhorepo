"""Transactional expiry/renewal and fencing for a shared LOCAL SQLite database.

Not a network/distributed lock. Independent PC/mobile DB files do not coordinate.
The generation persists after release to prevent stale token reuse.
"""
from contextlib import closing
from dataclasses import dataclass
from math import isfinite
import sqlite3
import time
import uuid

@dataclass(frozen=True)
class LeaseToken:
    scope: str
    owner: str
    token: str
    generation: int

class LeaseBusy(RuntimeError): pass
class LeaseLost(RuntimeError): pass

def verify_lease(db,lease,now=None):
    """Call inside the same write transaction as the protected operation."""
    now=time.time() if now is None else now
    row=db.execute("SELECT owner,token,generation,expires FROM work_lease WHERE scope=?",
                   (lease.scope,)).fetchone()
    if row is None or row[:3]!=(lease.owner,lease.token,lease.generation) or row[3]<=now:
        raise LeaseLost(f"Lease no longer current: {lease.scope}")

class LeaseStore:
    def __init__(self,path,*,clock=time.time):
        self.path=str(path);self.clock=clock
        with closing(self._connect()) as db,db:
            db.execute("CREATE TABLE IF NOT EXISTS work_lease (scope TEXT PRIMARY KEY,owner TEXT NOT NULL,token TEXT NOT NULL,generation INTEGER NOT NULL,expires REAL NOT NULL)")
    def _connect(self):return sqlite3.connect(self.path,timeout=15)
    def _ttl(self,ttl):
        if not isfinite(ttl) or ttl<=0:raise ValueError("TTL must be finite and positive")
    def acquire(self,scope,owner,ttl=60.):
        self._ttl(ttl)
        if any(not isinstance(v,str) or not v.strip() for v in (scope,owner)):raise ValueError("Scope and owner required")
        with closing(self._connect()) as db,db:
            db.execute("BEGIN IMMEDIATE")
            now=self.clock()
            row=db.execute("SELECT generation,expires FROM work_lease WHERE scope=?",(scope,)).fetchone()
            if row and row[1]>now:raise LeaseBusy(f"Scope busy: {scope}")
            gen=row[0]+1 if row else 1
            token=LeaseToken(scope,owner,uuid.uuid4().hex,gen)
            db.execute("INSERT INTO work_lease VALUES(?,?,?,?,?) ON CONFLICT(scope) DO UPDATE SET owner=excluded.owner,token=excluded.token,generation=excluded.generation,expires=excluded.expires",
                       (scope,owner,token.token,gen,now+ttl))
            return token
    def renew(self,lease,ttl=60.):
        self._ttl(ttl)
        with closing(self._connect()) as db,db:
            db.execute("BEGIN IMMEDIATE")
            now=self.clock()
            verify_lease(db,lease,now)
            db.execute("UPDATE work_lease SET expires=? WHERE scope=?",(now+ttl,lease.scope))
    def release(self,lease):
        with closing(self._connect()) as db,db:
            db.execute("BEGIN IMMEDIATE")
            verify_lease(db,lease,self.clock())
            db.execute("UPDATE work_lease SET expires=0 WHERE scope=?",(lease.scope,))
    def fenced_write(self,lease,callback):
        """Callback writes only into this same db and must not commit/rollback."""
        with closing(self._connect()) as db,db:
            db.execute("BEGIN IMMEDIATE")
            verify_lease(db,lease,self.clock())
            return callback(db)

"""Read-only content fingerprint for validating a cached pipeline stage."""
import hashlib,os,stat
from pathlib import Path

def fingerprint_stage_artifact(path,*,max_bytes=512*1024*1024):
    if type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid byte limit")
    path=Path(path)
    # Refuse leaf symlinks and non-regular streams before opening. On platforms
    # supporting O_NOFOLLOW, also refuse a leaf swapped before open.
    before=path.lstat()
    if not stat.S_ISREG(before.st_mode) or not 0<before.st_size<=max_bytes:
        raise ValueError("Invalid artifact size or type")
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_BINARY",0))
    def identity(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    digest=hashlib.sha256();total=0
    with os.fdopen(fd,"rb") as f:
        opened=os.fstat(f.fileno())
        if not stat.S_ISREG(opened.st_mode) or identity(before)!=identity(opened):raise ValueError("Artifact changed before read")
        while True:
            block=f.read(1024*1024)
            if not block:break
            total+=len(block)
            if total>max_bytes:raise ValueError("Artifact exceeded byte limit")
            digest.update(block)
        after=os.fstat(f.fileno())
    if total!=opened.st_size or identity(opened)!=identity(after) or identity(after)!=identity(path.lstat()):
        raise ValueError("Artifact changed during fingerprint")
    return {"schema_version":1,"bytes":total,"sha256":digest.hexdigest()}

def verify_stage_artifact(path,manifest,*,max_bytes=512*1024*1024):
    """Cache reuse is allowed only when the exact content matches the manifest."""
    if not isinstance(manifest,dict) or type(manifest.get("schema_version")) is not int or manifest["schema_version"]!=1 or type(manifest.get("bytes")) is not int or not isinstance(manifest.get("sha256"),str):
        return False
    try:return fingerprint_stage_artifact(path,max_bytes=max_bytes)==manifest
    except (OSError,ValueError):return False

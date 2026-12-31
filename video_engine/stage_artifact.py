"""Read-only content fingerprint for validating a cached pipeline stage."""
import hashlib,os,stat
from pathlib import Path

def _read_stage_artifact(path,*,max_bytes,output=None):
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
        buffer=bytearray(min(1024*1024,opened.st_size,max_bytes))
        view=memoryview(buffer)
        while True:
            count=f.readinto(buffer)
            if not count:break
            total+=count
            if total>max_bytes:raise ValueError("Artifact exceeded byte limit")
            digest.update(view[:count])
            if output is not None:output.write(view[:count])
        after=os.fstat(f.fileno())
    if total!=opened.st_size or identity(opened)!=identity(after) or identity(after)!=identity(path.lstat()):
        raise ValueError("Artifact changed during fingerprint")
    return {"schema_version":1,"bytes":total,"sha256":digest.hexdigest()}

def fingerprint_stage_artifact(path,*,max_bytes=512*1024*1024):
    return _read_stage_artifact(path,max_bytes=max_bytes)


def snapshot_verified_stage_artifact(path,manifest,destination,*,max_bytes=512*1024*1024,reuse_existing=False):
    """Copy verified content into a new immutable-by-convention snapshot.

    Hash and copy in one source pass. Publish with no replacement only after
    exact manifest and source identity checks. Caller owns the private directory.
    Opt-in resume may reuse an exact existing snapshot without reading the
    original source; an invalid existing snapshot is never replaced.
    """
    import tempfile
    if type(reuse_existing) is not bool:raise ValueError("Invalid snapshot reuse policy")
    if (not isinstance(manifest,dict) or set(manifest)!={"schema_version","bytes","sha256"} or
        type(manifest["schema_version"]) is not int or manifest["schema_version"]!=1 or
        type(max_bytes) is not int or type(manifest["bytes"]) is not int or not 0<manifest["bytes"]<=max_bytes or
        not isinstance(manifest["sha256"],str) or len(manifest["sha256"])!=64 or any(c not in "0123456789abcdef" for c in manifest["sha256"])):
        raise ValueError("Invalid snapshot manifest")
    destination=Path(destination)
    if destination.exists() or destination.is_symlink():
        if reuse_existing and verify_stage_artifact(destination,manifest,max_bytes=max_bytes):return dict(manifest)
        raise FileExistsError(destination)
    source=Path(path)
    info=source.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size!=manifest["bytes"]:raise ValueError("Snapshot source does not match manifest")
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        candidate=Path(folder)/"artifact"
        with candidate.open("xb") as out:
            actual=_read_stage_artifact(source,max_bytes=max_bytes,output=out)
        if actual!=manifest:raise ValueError("Snapshot source does not match manifest")
        try:os.link(candidate,destination)
        except FileExistsError:
            if not reuse_existing or not verify_stage_artifact(destination,manifest,max_bytes=max_bytes):raise
    return actual


def verify_stage_artifact(path,manifest,*,max_bytes=512*1024*1024):
    """Cache reuse is allowed only when the exact content matches the manifest."""
    if not isinstance(manifest,dict) or type(manifest.get("schema_version")) is not int or manifest["schema_version"]!=1 or type(manifest.get("bytes")) is not int or not isinstance(manifest.get("sha256"),str):
        return False
    # Size/type mismatch rejects without reading bytes; matching size still
    # requires the original race-aware full content fingerprint.
    if type(max_bytes) is not int or not 0<manifest["bytes"]<=max_bytes:return False
    digest=manifest["sha256"]
    if len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):return False
    try:
        info=Path(path).lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size!=manifest["bytes"]:return False
        return fingerprint_stage_artifact(path,max_bytes=max_bytes)==manifest
    except (OSError,ValueError):return False

def stage_cache_key(stage,version,inputs):
    """Bind cached bytes to stage version and canonical JSON input values."""
    import json
    if any(not isinstance(x,str) or not x for x in (stage,version)):raise ValueError("Invalid stage identity")
    raw=json.dumps([stage,version,inputs],sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def build_stage_cache_manifest(path,stage,version,inputs):
    return {"schema_version":1,"cache_key":stage_cache_key(stage,version,inputs),
            "artifact":fingerprint_stage_artifact(path)}

def verify_stage_cache(path,manifest,stage,version,inputs):
    if not isinstance(manifest,dict) or manifest.get("schema_version")!=1:return False
    return manifest.get("cache_key")==stage_cache_key(stage,version,inputs) and verify_stage_artifact(path,manifest.get("artifact"))

"""Opt-in transactional rendering with verified local resume and raw-data quota."""
from dataclasses import dataclass
from pathlib import Path
from hashlib import sha256
import json
import math

from .frame_checkpoint import FrameCheckpoint
from .encode import encode_mp4

@dataclass(frozen=True)
class CheckpointMovieResult:
    frames: int
    reused: int
    rendered: int
    raw_bytes: int


def make_checkpointed_movie(renderer,destination,cache_path,*,input_fingerprint,
                            renderer_version,width,height,fps,duration,max_raw_bytes):
    """Resume immutable raw RGBA frames; encode output atomically after rendering.

    input_fingerprint and renderer_version must change for changed assets/code.
    max_raw_bytes bounds logical frame payload, not SQLite overhead or MP4 size.
    The database is local; callers must not treat it as a distributed lock.
    """
    if any(type(v) is not int or v<=0 or v%2 for v in (width,height)):
        raise ValueError("Expected positive even dimensions")
    if not all(math.isfinite(v) and v>0 for v in (fps,duration)):
        raise ValueError("Invalid timing")
    if any(not isinstance(v,str) or not v.strip() for v in (input_fingerprint,renderer_version)):
        raise ValueError("Input fingerprint and renderer version required")
    if type(max_raw_bytes) is not int or max_raw_bytes<1:
        raise ValueError("Invalid raw quota")
    if Path(destination).resolve()==Path(cache_path).resolve():
        raise ValueError("Cache and destination must be different")
    frame_count=math.ceil(duration*fps)
    size=width*height*4
    raw_bytes=frame_count*size
    if raw_bytes>max_raw_bytes:
        raise MemoryError(f"Raw payload {raw_bytes} exceeds quota {max_raw_bytes}")
    params=[input_fingerprint,renderer_version,width,height,float(fps),float(duration)]
    key=sha256(json.dumps(params,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    checkpoint=FrameCheckpoint(cache_path,key,frame_count,size)
    reused=rendered=0

    def frames():
        nonlocal reused,rendered
        for i in range(frame_count):
            data=checkpoint.get(i)
            if data is None:
                data=renderer(i,i/fps)
                checkpoint.put(i,data)
                rendered+=1
            else:
                reused+=1
            yield data

    count=encode_mp4(frames(),destination,width,height,fps)
    return CheckpointMovieResult(count,reused,rendered,raw_bytes)

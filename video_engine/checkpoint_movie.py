"""Opt-in transactional rendering with verified local resume and raw-data quota."""
from dataclasses import dataclass,replace
from time import monotonic,sleep
from pathlib import Path
from hashlib import sha256
import json
import math
import os
from tempfile import TemporaryDirectory
from contextlib import nullcontext
from uuid import uuid4
from .work_lease import LeaseStore,LeaseLost,LeaseHeartbeat

from .frame_checkpoint import FrameCheckpoint
from .checkpoint_storage import cache_stats
from .render_disk_budget import require_render_disk
from .encode import encode_mp4,EncoderFailure
from .staged_watch import StagedOutputWatch

class RenderCancelled(RuntimeError):
    """Cooperative cancellation; previous output and saved frames are retained."""

@dataclass(frozen=True)
class RenderProgress:
    stage: str
    reused: int
    rendered: int
    total: int
    @property
    def prepared(self):return self.reused+self.rendered

@dataclass(frozen=True)
class RenderAttempt:
    attempt: int
    status: str
    elapsed_seconds: float
    backoff_seconds: float = 0.

@dataclass(frozen=True)
class CheckpointMovieResult:
    frames: int
    reused: int
    rendered: int
    raw_bytes: int
    attempts: tuple[RenderAttempt,...] = ()


def make_checkpointed_movie(renderer,destination,cache_path,*,input_fingerprint,
                            renderer_version,width,height,fps,duration,max_raw_bytes,exclusive=False,lease_owner=None,lease_ttl=120.,
                            disk_reserve_bytes=None,output_estimate_bytes=None,disk_check_interval=None,max_output_bytes=None,output_poll_seconds=None,cancel_requested=None,progress=None,progress_interval=1):
    """Resume immutable raw RGBA frames; encode output atomically after rendering.

    input_fingerprint and renderer_version must change for changed assets/code.
    max_raw_bytes bounds logical frame payload, not SQLite overhead or MP4 size.
    With exclusive=True, the same local DB guards frame writes and final publish.
    All competing callers must opt in; this is not a distributed lock.
    Periodic disk checks are conservative estimates. max_output_bytes limits
    publication and checks staged files between frames. FFmpeg buffering and
    final flush can exceed the monitored size before the next check.
    Optional progress callback emits prepared-frame counts and ready_to_publish.
    This is not encoder completion; callback exceptions abort before publishing.
    Cancellation is cooperative between frames and before publication; a
    running renderer or encoder flush is not forcibly interrupted.
    """
    if any(type(v) is not int or v<=0 or v%2 for v in (width,height)):
        raise ValueError("Expected positive even dimensions")
    if not all(math.isfinite(v) and v>0 for v in (fps,duration)):
        raise ValueError("Invalid timing")
    if any(not isinstance(v,str) or not v.strip() for v in (input_fingerprint,renderer_version)):
        raise ValueError("Input fingerprint and renderer version required")
    if type(max_raw_bytes) is not int or max_raw_bytes<1:
        raise ValueError("Invalid raw quota")
    if disk_reserve_bytes is not None and (type(disk_reserve_bytes) is not int or disk_reserve_bytes<0):
        raise ValueError("Invalid disk reserve")
    if output_estimate_bytes is not None and (type(output_estimate_bytes) is not int or output_estimate_bytes<0):
        raise ValueError("Invalid output estimate")
    if output_estimate_bytes is not None and disk_reserve_bytes is None:
        raise ValueError("Output estimate requires disk preflight")
    if disk_check_interval is not None and (type(disk_check_interval) is not int or disk_check_interval<1 or disk_reserve_bytes is None):
        raise ValueError("Disk check interval requires positive interval and preflight")
    if max_output_bytes is not None and (type(max_output_bytes) is not int or max_output_bytes<1):
        raise ValueError("Invalid output size limit")
    if output_poll_seconds is not None and (max_output_bytes is None or not math.isfinite(output_poll_seconds) or not .01<=output_poll_seconds<=60):
        raise ValueError("Output polling requires output limit and interval 0.01–60 seconds")
    if type(progress_interval) is not int or progress_interval<1:raise ValueError("Invalid progress interval")
    if progress is not None and not callable(progress):raise TypeError("Expected progress callback")
    if cancel_requested is not None and not callable(cancel_requested):raise TypeError("Expected cancellation callback")
    def check_cancel():
        if cancel_requested is not None and cancel_requested():raise RenderCancelled("Render cancelled; checkpoint retained")
    check_cancel()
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
    lease_store=LeaseStore(cache_path) if exclusive else None
    lease=lease_store.acquire(key,lease_owner or uuid4().hex,lease_ttl) if lease_store else None

    heartbeat=None
    def emit(stage):
        if progress is not None:progress(RenderProgress(stage,reused,rendered,frame_count))
    def check_space():
        saved=cache_stats(cache_path).raw_payload_bytes
        require_render_disk(cache_path,destination,missing_frame_bytes=max(0,raw_bytes-saved),
            output_estimate_bytes=raw_bytes if output_estimate_bytes is None else output_estimate_bytes,
            reserve_bytes=disk_reserve_bytes)
    def check_output(path):
        if max_output_bytes is not None and path.stat().st_size>max_output_bytes:
            raise ValueError("Encoded output exceeds publication limit")
    def check_staged(directory):
        if max_output_bytes is None or directory is None:return
        # This is our private TemporaryDirectory, not the user's output folder.
        total=0
        for file in Path(directory).glob("*.mp4"):
            try:total+=file.stat().st_size
            except FileNotFoundError:pass
        if total>max_output_bytes:
            raise ValueError("Staged encoding exceeds monitored output limit")
    def monitor(directory):
        return StagedOutputWatch(directory,max_output_bytes,output_poll_seconds) if output_poll_seconds is not None else nullcontext()
    def frames(staging_directory=None,watch=None):
        nonlocal reused,rendered
        for i in range(frame_count):
            check_cancel()
            if watch is not None:watch.check()
            check_staged(staging_directory)
            if disk_check_interval is not None and i>0 and i%disk_check_interval==0:check_space()
            if heartbeat:heartbeat.check()
            if lease_store:lease_store.renew(lease,lease_ttl)
            data=checkpoint.get(i)
            if data is None:
                data=renderer(i,i/fps)
                if watch is not None:watch.check()
                if heartbeat:heartbeat.check()
                checkpoint.put(i,data,lease=lease)
                rendered+=1
            else:
                reused+=1
            if (reused+rendered)%progress_interval==0 or reused+rendered==frame_count:emit("frame_prepared")
            check_cancel()
            yield data

    try:
        check_cancel()
        emit("started")
        if disk_reserve_bytes is not None:check_space()
        if lease_store:
            dest=Path(destination).resolve()
            with LeaseHeartbeat(lease_store,lease,lease_ttl) as heartbeat, TemporaryDirectory(dir=dest.parent) as d:
                staged=Path(d)/"movie.mp4"
                with monitor(d) as watch:
                    count=encode_mp4(frames(d,watch),staged,width,height,fps)
                    if watch is not None:watch.check()
                heartbeat.check()
                check_output(staged)
                emit("ready_to_publish")
                check_cancel()
                # An expired/replaced lease cannot publish the staged output.
                lease_store.fenced_write(lease,lambda db:(check_cancel(),os.replace(staged,dest)))
        elif max_output_bytes is not None or cancel_requested is not None or progress is not None:
            dest=Path(destination).resolve()
            with TemporaryDirectory(dir=dest.parent) as d:
                staged=Path(d)/"movie.mp4"
                with monitor(d) as watch:
                    count=encode_mp4(frames(d,watch),staged,width,height,fps)
                    if watch is not None:watch.check()
                check_output(staged)
                emit("ready_to_publish")
                check_cancel()
                os.replace(staged,dest)
        else:
            count=encode_mp4(frames(),destination,width,height,fps)
        return CheckpointMovieResult(count,reused,rendered,raw_bytes)
    finally:
        if lease_store:
            try:lease_store.release(lease)
            except LeaseLost:pass


def retry_checkpointed_movie(renderer,destination,cache_path,*,max_attempts=2,retry_if,on_retry=None,backoff_seconds=0.,**options):
    """Replay a checkpointed encode only when caller approves EncoderFailure.

    A bounded policy makes retry explicit; other errors, cancellation and lease
    loss propagate. Each attempt acquires a fresh local exclusive lease.
    The callback receives (failed attempt number, exception) before retry.
    Optional exponential delay is capped at ten seconds and cancellable.
    Successful return includes attempt records, not exception messages.
    """
    if type(max_attempts) is not int or not 1<=max_attempts<=5:raise ValueError("Invalid retry limit")
    if type(backoff_seconds) not in (int,float) or not math.isfinite(backoff_seconds) or not 0<=backoff_seconds<=5:raise ValueError("Invalid retry backoff")
    if not callable(retry_if) or (on_retry is not None and not callable(on_retry)):raise TypeError("Expected retry callbacks")
    if "exclusive" in options and options["exclusive"] is not True:raise ValueError("Retry requires local exclusive lease")
    options["exclusive"]=True
    records=[];cancel=options.get("cancel_requested")
    if cancel is not None and not callable(cancel):raise TypeError("Expected cancellation callback")
    for attempt in range(1,max_attempts+1):
        start=monotonic()
        try:
            result=make_checkpointed_movie(renderer,destination,cache_path,**options)
        except EncoderFailure as exc:
            if attempt==max_attempts or not retry_if(exc):raise
            delay=min(10.,backoff_seconds*2**(attempt-1))
            records.append(RenderAttempt(attempt,"encoder_failure",monotonic()-start,delay))
            if on_retry is not None:on_retry(attempt,exc)
            remaining=delay
            while remaining>0:
                if cancel is not None and cancel():raise RenderCancelled("Cancelled before retry")
                interval=min(.05,remaining);sleep(interval);remaining-=interval
            if cancel is not None and cancel():raise RenderCancelled("Cancelled before retry")
        else:
            records.append(RenderAttempt(attempt,"completed",monotonic()-start))
            return replace(result,attempts=tuple(records))

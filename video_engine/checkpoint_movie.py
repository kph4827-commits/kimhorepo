"""Opt-in transactional rendering with verified local resume and raw-data quota."""
from dataclasses import dataclass,replace,asdict
from time import monotonic,sleep
from pathlib import Path
from hashlib import sha256
import json
import math
import os
from tempfile import TemporaryDirectory,NamedTemporaryFile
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
    attempt_log_written: bool | None = None
    attempt_run_id: str | None = None
    retention_diagnostics: dict | None = None
    retention_diagnostics_written: bool | None = None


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


def retry_checkpointed_movie(renderer,destination,cache_path,*,max_attempts=2,retry_if,on_retry=None,backoff_seconds=0.,attempt_log=None,attempt_log_dir=None,retention_keep=None,retention_min_age_seconds=86400,retention_max_entries=10000,**options):
    """Retry only caller-approved EncoderFailure with an exclusive local lease.

    Optional atomic sidecar records sanitized categories (no exception messages
    or paths). It is independent of video publication; a final log write failure
    is reported by attempt_log_written=False without misreporting valid video.
    attempt_log_dir opts into unique per-run files in an existing directory;
    no automatic deletion is performed. Fixed log paths retain latest-run behavior.
    """
    if type(max_attempts) is not int or not 1<=max_attempts<=5:raise ValueError("Invalid retry limit")
    if type(backoff_seconds) not in (int,float) or not math.isfinite(backoff_seconds) or not 0<=backoff_seconds<=5:raise ValueError("Invalid retry backoff")
    if not callable(retry_if) or (on_retry is not None and not callable(on_retry)):raise TypeError("Expected retry callbacks")
    if "exclusive" in options and options["exclusive"] is not True:raise ValueError("Retry requires local exclusive lease")
    options["exclusive"]=True
    if attempt_log is not None and attempt_log_dir is not None:raise ValueError("Choose a fixed log or per-run log directory")
    if retention_keep is not None:
        if attempt_log_dir is None or type(retention_keep) is not int or retention_keep<1 or type(retention_max_entries) is not int or not 1<=retention_max_entries<=100000 or not math.isfinite(retention_min_age_seconds) or retention_min_age_seconds<0:raise ValueError("Invalid retention diagnostics settings")
    run_id=uuid4().hex
    records=[];cancel=options.get("cancel_requested");log=None if attempt_log is None else Path(attempt_log).resolve()
    if attempt_log_dir is not None:
        directory=Path(attempt_log_dir).resolve(strict=True)
        if not directory.is_dir():raise ValueError("Expected existing attempt log directory")
        log=directory/("render-attempt-"+run_id+".json")
    if cancel is not None and not callable(cancel):raise TypeError("Expected cancellation callback")
    cache=Path(cache_path).resolve()
    if log is not None and log in (Path(destination).resolve(),cache,Path(str(cache)+"-wal"),Path(str(cache)+"-shm"),Path(str(cache)+"-journal")):raise ValueError("Attempt log aliases output or cache")
    def persist(status,retention=None):
        if log is None:return None
        tmp=None
        try:
            with NamedTemporaryFile(dir=log.parent,suffix=".json",delete=False,mode="w",encoding="utf-8") as f:
                tmp=Path(f.name)
                payload={"schema_version":1,"run_id":run_id,"status":status,"attempts":[asdict(r) for r in records]}
                if retention is not None:payload["retention_diagnostics"]=retention
                json.dump(payload,f,allow_nan=False)
            os.replace(tmp,log);return True
        finally:
            if tmp is not None:tmp.unlink(missing_ok=True)
    def category(exc):
        if isinstance(exc,RenderCancelled):return "cancelled"
        if isinstance(exc,LeaseLost):return "lease_lost"
        if isinstance(exc,EncoderFailure):return "encoder_failure"
        return "other_failure"
    def retention_report():
        if retention_keep is None:return None
        from .attempt_log_retention import plan_attempt_log_retention
        try:
            plan=plan_attempt_log_retention(directory,keep=retention_keep,min_age_seconds=retention_min_age_seconds,max_entries=retention_max_entries)
            return {"status":"available","dry_run":True,"finalized_logs":plan["finalized_logs"],
                "candidate_count":len(plan["candidates"]),"candidate_bytes":plan["candidate_bytes"],"ignored_entries":plan["ignored_entries"]}
        except Exception:return {"status":"unavailable","dry_run":True}
    persist("running")
    try:
        for attempt in range(1,max_attempts+1):
            start=monotonic()
            try:
                result=make_checkpointed_movie(renderer,destination,cache_path,**options)
            except EncoderFailure as exc:
                delay=min(10.,backoff_seconds*2**(attempt-1))
                records.append(RenderAttempt(attempt,"encoder_failure",monotonic()-start,0.))
                if attempt==max_attempts or not retry_if(exc):raise
                records[-1]=replace(records[-1],backoff_seconds=delay)
                persist("retry_wait")
                if on_retry is not None:on_retry(attempt,exc)
                remaining=delay
                while remaining>0:
                    if cancel is not None and cancel():raise RenderCancelled("Cancelled before retry")
                    interval=min(.05,remaining);sleep(interval);remaining-=interval
                if cancel is not None and cancel():raise RenderCancelled("Cancelled before retry")
            except Exception as exc:
                records.append(RenderAttempt(attempt,category(exc),monotonic()-start));raise
            else:
                records.append(RenderAttempt(attempt,"completed",monotonic()-start))
                try:written=persist("completed")
                except OSError:written=False
                retention=retention_report()
                diagnostics_written=None if retention is None else False
                if retention is not None and written:
                    try:diagnostics_written=persist("completed",retention)
                    except OSError:pass  # Original finalized record remains intact.
                return replace(result,attempts=tuple(records),attempt_log_written=written,attempt_run_id=run_id,retention_diagnostics=retention,retention_diagnostics_written=diagnostics_written)
    except Exception as exc:
        terminal=category(exc);written=False
        try:written=persist(terminal)
        except OSError:exc.add_note("Attempt-log write failed")
        if retention_keep is not None:
            retention=retention_report()
            exc.add_note("Attempt-log retention diagnostics: "+json.dumps(retention,sort_keys=True))
            if written:
                try:persist(terminal,retention)
                except OSError:exc.add_note("Retention diagnostic write failed")
        raise

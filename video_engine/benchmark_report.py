"""Portable JSON reporting of local scene encoding measurements."""
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile
import json,os,platform,subprocess

def benchmark_environment():
    """Capture runtime metadata, not a measurement of GPU capabilities."""
    try:
        lines=subprocess.check_output(["ffmpeg","-version"],text=True,timeout=5).splitlines()
        ffmpeg=lines[0] if lines else None
    except (OSError,subprocess.SubprocessError):ffmpeg=None
    try:affinity=sorted(os.sched_getaffinity(0))
    except (AttributeError,OSError):affinity=None
    return {"cpu_affinity":affinity,"platform":platform.system(),"machine":platform.machine(),
            "logical_cpu_count":os.cpu_count(),"python_version":platform.python_version(),
            "ffmpeg":ffmpeg}

def benchmark_load_sample(stage="report_write"):
    """Diagnostic instantaneous host load; deliberately excluded from identity."""
    try:load=list(os.getloadavg())
    except (AttributeError,OSError):load=None
    return {"load_average_1_5_15m":load,"sampled_at":stage}

def write_benchmark_report(rows,summary,destination,*,environment=None,run_load=None):
    """Atomically write versioned JSON with per-scene/profiles and host data.

    Source frame factories and assets are not serialized, only result metadata.
    Exact PSNR is represented by null; nonfinite numbers are rejected.
    """
    dest=Path(destination)
    rows=tuple(rows);summary=tuple(summary)
    if not rows or not summary:raise ValueError("Empty benchmark report")
    payload={"schema_version":1,"environment":benchmark_environment() if environment is None else dict(environment),
             "host_load":benchmark_load_sample(),"scenes":[asdict(r) for r in rows],"profiles":[asdict(p) for p in summary],
             "notes":"Wall-time includes rendering and encoder startup. RGB pixel error is not perceptual quality."}
    if run_load is not None:payload["run_load"]=run_load
    encoded=json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    tmp=None
    try:
        with NamedTemporaryFile(dir=dest.parent,suffix=".json",delete=False,mode="w",encoding="utf-8") as f:
            tmp=Path(f.name);f.write(encoded)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return json.loads(encoded)

def run_benchmark_report(scenes,profiles,destination,*,repetitions=3,max_frames=300):
    """Run measured scene suite and bracket it with diagnostic host load samples.

    Reject environment identity change across the run. Report-write load remains
    separate; before/after load averages are not isolated encoder utilization.
    """
    from .encoding_suite import benchmark_scene_suite
    env=benchmark_environment();before=benchmark_load_sample("before_suite")
    rows,summary=benchmark_scene_suite(scenes,profiles,repetitions=repetitions,max_frames=max_frames)
    after=benchmark_load_sample("after_suite")
    if benchmark_environment()!=env:raise ValueError("Benchmark environment changed during suite")
    return write_benchmark_report(rows,summary,destination,environment=env,run_load={"before":before,"after":after})

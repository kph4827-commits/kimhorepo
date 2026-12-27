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

def benchmark_load_sample():
    """Diagnostic instantaneous host load; deliberately excluded from identity."""
    try:load=list(os.getloadavg())
    except (AttributeError,OSError):load=None
    return {"load_average_1_5_15m":load,"sampled_at":"report_write"}

def write_benchmark_report(rows,summary,destination,*,environment=None):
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
    encoded=json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    tmp=None
    try:
        with NamedTemporaryFile(dir=dest.parent,suffix=".json",delete=False,mode="w",encoding="utf-8") as f:
            tmp=Path(f.name);f.write(encoded)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return json.loads(encoded)

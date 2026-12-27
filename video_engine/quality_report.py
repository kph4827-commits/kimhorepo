"""Atomic versioned timeline report from decoded video quality comparison."""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

def compare_timed_mp4_report(movie,reference,destination,**options):
    """Compare actual decoded frames and publish a machine-readable QA report.

    The timeline retains caller-defined shot ordering. Empty shots remain
    unverified and are not counted as pass. Failed comparisons are exported;
    exceptions never replace an earlier report.
    """
    from .decoded_quality import compare_timed_mp4
    dest=Path(destination)
    if dest.resolve()==Path(movie).resolve():raise ValueError("Report aliases movie")
    result=compare_timed_mp4(movie,reference,**options)
    shots=result.get("shots",[])
    timeline=[{key:shot[key] for key in ("name","start_seconds","end_seconds","frames","passed","severity","failed_frames","gap_intervals","gap_excess_ms")} for shot in shots]
    counts={severity:sum(s["severity"]==severity for s in timeline) for severity in ("pass","low","high","unverified")}
    payload={"schema_version":1,"report_type":"decoded_timed_quality","passed":result["passed"],
             "summary":{"frames":result["frames"],"shots_evaluated":len(shots),"severity_counts":counts,
                        "unassigned_frames":result.get("unassigned_frames"),"excess_intervals":result["reference_gaps"]["excess_intervals"]},
             "timeline":timeline,"comparison":result,
             "notes":"Sampled RGB/timestamp checks; not perceptual or source-motion validation."}
    data=json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    tmp=None
    try:
        with NamedTemporaryFile(dir=dest.parent,suffix=".json",delete=False,mode="w",encoding="utf-8") as f:
            tmp=Path(f.name);f.write(data)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return payload
